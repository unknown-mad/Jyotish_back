"""Rashifal (horoscope) API - fetch/save daily/weekly/monthly via Vedika API and DB."""

from datetime import date, timedelta
from typing import Any, Dict, List, Optional

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..models import Rashifal
from ..services.vedika_client import VedikaClient, get_vedika_client

router = APIRouter()

# Delhi default for Vedika horoscope API (datetime + lat/lng required)
_DEFAULT_LAT, _DEFAULT_LNG = 28.6139, 77.2090

ZODIAC_SIGNS = [
    "Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
    "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces",
]

NO_PREDICTION_TEXT = "No prediction available."


class RashifalRequest(BaseModel):
    zodiac_sign: str
    period: str = "daily"  # daily, weekly, monthly
    prediction: Optional[str] = None
    date: Optional[str] = None  # YYYY-MM-DD, default today
    details: Optional[Dict[str, str]] = None  # { general, love, career, health, finance } for daily rashifal response


class RashifalItem(BaseModel):
    date: str
    zodiac_sign: str
    period: str
    prediction: Optional[Any] = None  # str or dict with general, love, career, health, finance, lucky_*
    source: Optional[str] = None
    lucky_number: Optional[str] = None
    lucky_color: Optional[str] = None
    lucky_time: Optional[str] = None
    details: Optional[Dict[str, Any]] = None  # may include general, love, career, health, finance, etc.
    planetary_positions: Optional[Dict[str, Any]] = None  # Vedika: { sun, moon, mars } with sign, degree

    class Config:
        from_attributes = True


class WeeklyRashifalResponse(BaseModel):
    """Weekly endpoint returns week range + items so frontend can show correct period."""
    week_start: str  # YYYY-MM-DD (Monday)
    week_end: str    # YYYY-MM-DD (Sunday)
    items: List[RashifalItem]


class MonthlyRashifalResponse(BaseModel):
    """Monthly endpoint returns month range + items."""
    month_start: str  # YYYY-MM-DD (1st)
    month_end: str    # YYYY-MM-DD (last day)
    items: List[RashifalItem]


class YearlyRashifalResponse(BaseModel):
    """Yearly endpoint returns year range + items."""
    year_start: str  # YYYY-MM-DD (Jan 1st)
    year_end: str    # YYYY-MM-DD (Dec 31st)
    items: List[RashifalItem]


# Deterministic lucky values by sign + date (no DB columns needed)
LUCKY_NUMBERS = ["3", "6", "5", "2", "1", "8", "9", "7", "4", "10", "11", "7"]
LUCKY_COLORS = [
    "Red", "Green", "Yellow", "White", "Gold", "Blue", "Pink", "Maroon",
    "Saffron", "Brown", "Sky Blue", "Sea Green",
]


def _lucky_for_sign(sign: str, d: str) -> tuple:
    sign_lower = (sign or "").strip().lower()
    idx = next((i for i, s in enumerate(ZODIAC_SIGNS) if s.lower() == sign_lower), 0)
    n = LUCKY_NUMBERS[idx % len(LUCKY_NUMBERS)]
    c = LUCKY_COLORS[idx % len(LUCKY_COLORS)]
    # Time from date hash so it's stable per day
    day_hash = sum(ord(x) for x in d) % 24
    hour = (9 + day_hash % 8)
    t = f"{hour}:30 AM" if hour < 12 else f"{hour - 12}:30 PM"
    return n, c, t


def _rashifal_item(r, lucky: Optional[tuple] = None) -> RashifalItem:
    details = getattr(r, "prediction_details", None)
    if details is not None and not isinstance(details, dict):
        details = None
    n, c, t = lucky or _lucky_for_sign(r.zodiac_sign, r.date)
    if details:
        n = str(details.get("lucky_number", n)) if details.get("lucky_number") is not None else n
        c = details.get("lucky_color") or c
        t = details.get("lucky_time") or t
    # Frontend expects prediction as string or object; use details (dict) when present so sections render
    prediction_out = details if details else r.prediction
    planetary = getattr(r, "planetary_positions", None)
    if planetary is not None and not isinstance(planetary, dict):
        planetary = None
    return RashifalItem(
        date=r.date,
        zodiac_sign=r.zodiac_sign,
        period=r.period,
        prediction=prediction_out,
        source=r.source,
        lucky_number=n,
        lucky_color=c,
        lucky_time=t,
        details=details,
        planetary_positions=planetary,
    )


def _today_str() -> str:
    return date.today().isoformat()


DETAILS_KEYS = ("general", "love", "career", "health", "finance")


def _extract_details(d: Optional[Dict]) -> Optional[Dict[str, str]]:
    """Extract { general, love, career, health, finance } from a dict. Returns None if none present."""
    if not d or not isinstance(d, dict):
        return None
    details = {}
    for k in DETAILS_KEYS:
        v = d.get(k)
        if v and str(v).strip():
            details[k] = str(v).strip()
    return details if details else None


def _prediction_from_item(item: Dict) -> str:
    """Get summary prediction from item: general, or first of prediction/horoscope/overall, or combined details."""
    general = (item.get("general") or "").strip()
    if general:
        return general
    pred = (item.get("prediction") or item.get("horoscope") or item.get("overall") or item.get("text") or "").strip()
    if pred:
        return pred
    details = _extract_details(item)
    if details:
        return details.get("general") or next(iter(details.values()), "")
    return ""


def _normalize_vedika_horoscope(data: Any, period: str, date_key: str) -> List[Dict[str, Any]]:
    """
    Normalize Vedika horoscope API response to list of {zodiac_sign, prediction, details?, lucky_*}.
    Handles: data with general/love/career/health/finance, data.predictions[], data.signs{}, or single prediction.
    """
    out: List[Dict[str, Any]] = []
    if not data:
        return out
    if isinstance(data, list):
        for item in data:
            if isinstance(item, dict):
                sign = (item.get("sign") or item.get("zodiac_sign") or item.get("zodiacSign") or "").strip()
                if not sign and len(out) < len(ZODIAC_SIGNS):
                    sign = ZODIAC_SIGNS[len(out)] if len(out) < len(ZODIAC_SIGNS) else ""
                pred = _prediction_from_item(item)
                details = _extract_details(item)
                out.append({
                    "zodiac_sign": sign or (ZODIAC_SIGNS[len(out)] if len(out) < len(ZODIAC_SIGNS) else "Unknown"),
                    "prediction": pred,
                    "details": details,
                    "lucky_number": item.get("lucky_number") or item.get("luckyNumber"),
                    "lucky_color": item.get("lucky_color") or item.get("luckyColor"),
                    "lucky_time": item.get("lucky_time") or item.get("luckyTime"),
                })
        if out:
            return out
    if isinstance(data, dict):
        details = _extract_details(data)
        general = (data.get("general") or "").strip() if isinstance(data, dict) else ""
        if details or general:
            pred = general or (details.get("general") if details else "") or ""
            for sign in ZODIAC_SIGNS:
                out.append({
                    "zodiac_sign": sign,
                    "prediction": pred,
                    "details": details,
                    "lucky_number": data.get("lucky_number") or data.get("luckyNumber"),
                    "lucky_color": data.get("lucky_color") or data.get("luckyColor"),
                    "lucky_time": data.get("lucky_time") or data.get("luckyTime"),
                })
            return out
        predictions = data.get("predictions") or data.get("horoscopes") or data.get("signs")
        if isinstance(predictions, list):
            return _normalize_vedika_horoscope(predictions, period, date_key)
        if isinstance(predictions, dict):
            for sign in ZODIAC_SIGNS:
                val = predictions.get(sign) or predictions.get(sign.lower())
                if isinstance(val, dict):
                    pred = _prediction_from_item(val)
                    details = _extract_details(val)
                else:
                    pred = str(val).strip() if val else ""
                    details = None
                out.append({
                    "zodiac_sign": sign,
                    "prediction": pred,
                    "details": details,
                    "lucky_number": None,
                    "lucky_color": None,
                    "lucky_time": None,
                })
            return out
        single = data.get("overall") or data.get("prediction") or data.get("horoscope") or data.get("description")
        if single:
            for sign in ZODIAC_SIGNS:
                out.append({
                    "zodiac_sign": sign,
                    "prediction": str(single).strip(),
                    "details": None,
                    "lucky_number": data.get("lucky_number") or data.get("luckyNumber"),
                    "lucky_color": data.get("lucky_color") or data.get("luckyColor"),
                    "lucky_time": data.get("lucky_time") or data.get("luckyTime"),
                })
            return out
        for sign in ZODIAC_SIGNS:
            val = data.get(sign) or data.get(sign.lower())
            if isinstance(val, dict):
                pred = _prediction_from_item(val)
                details = _extract_details(val)
            else:
                pred = str(val).strip() if val else ""
                details = None
            out.append({
                "zodiac_sign": sign,
                "prediction": pred,
                "details": details,
                "lucky_number": None,
                "lucky_color": None,
                "lucky_time": None,
            })
        if any(o["prediction"] for o in out):
            return out
    return out


async def _fetch_external_daily(sign: str) -> Optional[str]:
    """Fetch daily horoscope from optional external API. Returns prediction or None."""
    base = (settings.HOROSCOPE_API_URL or "").strip().rstrip("/")
    if not base:
        return None
    try:
        url = f"{base}/horoscope/today/{sign.lower()}"
        async with httpx.AsyncClient(timeout=10.0) as client:
            r = await client.get(url)
            if r.status_code != 200:
                return None
            data = r.json()
            if isinstance(data, dict):
                return data.get("horoscope") or data.get("prediction") or data.get("description")
            return None
    except Exception:
        return None


async def _ensure_today_rashifal(db: Session, today: str, client: Optional[VedikaClient] = None) -> List[Rashifal]:
    """Ensure DB has today's rashifal for all 12 signs. Try Vedika first if client has key; else seed."""
    existing = db.query(Rashifal).filter(Rashifal.date == today, Rashifal.period == "daily").all()
    by_sign = {r.zodiac_sign.lower(): r for r in existing}
    if len(by_sign) >= 12:
        return list(existing)
    vedika_items: List[Dict[str, Any]] = []
    if client and client.api_key:
        try:
            dt_iso = f"{today}T12:00:00+05:30"
            raw = await client.get_horoscope("daily", dt_iso, _DEFAULT_LAT, _DEFAULT_LNG)
            vedika_items = _normalize_vedika_horoscope(raw, "daily", today)
        except Exception:
            pass
    out = []
    for sign in ZODIAC_SIGNS:
        if sign.lower() in by_sign:
            out.append(by_sign[sign.lower()])
            continue
        pred = NO_PREDICTION_TEXT
        source = "seed"
        lucky_n, lucky_c, lucky_t = None, None, None
        match = next((v for v in vedika_items if (v.get("zodiac_sign") or "").lower() == sign.lower()), None)
        if match and (match.get("prediction") or "").strip():
            pred = (match.get("prediction") or "").strip()
            source = "vedika"
            lucky_n, lucky_c = match.get("lucky_number"), match.get("lucky_color")
            lucky_t = match.get("lucky_time")
        if not match and not vedika_items:
            ext = await _fetch_external_daily(sign)
            if ext:
                pred, source = ext, "external"
        details_json = match.get("details") if match and isinstance(match.get("details"), dict) else None
        r = Rashifal(date=today, zodiac_sign=sign, period="daily", prediction=pred, source=source, prediction_details=details_json)
        db.add(r)
        out.append(r)
    db.commit()
    for r in out:
        db.refresh(r)
    return out


def _week_start_str(d: Optional[date] = None) -> str:
    """Return Monday of the week for d (or today) as YYYY-MM-DD."""
    d = d or date.today()
    # Monday = 0
    weekday = d.weekday()
    monday = d - timedelta(days=weekday)
    return monday.isoformat()


def _week_end_str(week_start: str) -> str:
    """Return Sunday of the week (week_start is Monday)."""
    start = date.fromisoformat(week_start)
    sunday = start + timedelta(days=6)
    return sunday.isoformat()


def _month_start_str(d: Optional[date] = None) -> str:
    """First day of month as YYYY-MM-DD."""
    d = d or date.today()
    return d.replace(day=1).isoformat()


def _month_end_str(month_start: str) -> str:
    """Last day of month (month_start is 1st)."""
    start = date.fromisoformat(month_start)
    if start.month == 12:
        end = start.replace(year=start.year + 1, month=1, day=1) - timedelta(days=1)
    else:
        end = start.replace(month=start.month + 1, day=1) - timedelta(days=1)
    return end.isoformat()


def _year_start_str(d: Optional[date] = None) -> str:
    """First day of year as YYYY-MM-DD."""
    d = d or date.today()
    return d.replace(month=1, day=1).isoformat()


def _year_end_str(year_start: str) -> str:
    """Last day of year (year_start is Jan 1st)."""
    start = date.fromisoformat(year_start)
    end = start.replace(year=start.year + 1, month=1, day=1) - timedelta(days=1)
    return end.isoformat()


def _normalize_sandbox_weekly_item(data: Dict[str, Any]) -> Dict[str, Any]:
    """Map Vedika sandbox GET /horoscope/weekly?sign= response to our item shape."""
    pred = data.get("prediction") or {}
    if not isinstance(pred, dict):
        pred = {}
    sign_str = (data.get("sign") or "aries").strip()
    zodiac_sign = sign_str.title() if sign_str else "Aries"
    overview = (pred.get("overview") or pred.get("general") or "").strip()
    details = {}
    if overview:
        details["general"] = overview
    for k in ("love", "career", "health"):
        v = (pred.get(k) or "").strip()
        if v:
            details[k] = v
    advice = (pred.get("advice") or "").strip()
    if advice:
        details["advice"] = advice
    return {
        "zodiac_sign": zodiac_sign,
        "prediction": overview or advice or next(iter(pred.values()), ""),
        "details": details if details else None,
    }


def _normalize_sandbox_monthly_item(data: Dict[str, Any]) -> Dict[str, Any]:
    """Map Vedika sandbox GET /horoscope/monthly?sign= response to our item shape."""
    pred = data.get("prediction") or {}
    if not isinstance(pred, dict):
        pred = {}
    sign_str = (data.get("sign") or "aries").strip()
    zodiac_sign = sign_str.title() if sign_str else "Aries"
    overview = (pred.get("overview") or "").strip()
    details: Dict[str, Any] = {}
    if overview:
        details["general"] = overview
    key_dates = pred.get("key_dates")
    if isinstance(key_dates, list) and key_dates:
        details["key_dates"] = key_dates
    focus_areas = pred.get("focus_areas")
    if isinstance(focus_areas, list) and focus_areas:
        details["focus_areas"] = focus_areas
    return {
        "zodiac_sign": zodiac_sign,
        "prediction": overview or (", ".join(focus_areas) if isinstance(focus_areas, list) else ""),
        "details": details if details else None,
    }


async def _ensure_weekly_rashifal(db: Session, week_start: str, client: Optional[VedikaClient] = None) -> List[Rashifal]:
    """Ensure DB has weekly rashifal for all 12 signs. Vedika sandbox (UAT): GET weekly by sign; production: POST or seed."""
    existing = db.query(Rashifal).filter(Rashifal.date == week_start, Rashifal.period == "weekly").all()
    by_sign = {r.zodiac_sign.lower(): r for r in existing}
    if len(by_sign) >= 12:
        return list(existing)
    vedika_items: List[Dict[str, Any]] = []
    if client:
        try:
            if getattr(client, "_sandbox", False):
                for sign in ZODIAC_SIGNS:
                    data = await client.get_horoscope_weekly_by_sign(sign)
                    if data and isinstance(data, dict):
                        vedika_items.append(_normalize_sandbox_weekly_item(data))
            elif client.api_key:
                dt_iso = f"{week_start}T12:00:00+05:30"
                raw = await client.get_horoscope("weekly", dt_iso, _DEFAULT_LAT, _DEFAULT_LNG)
                vedika_items = _normalize_vedika_horoscope(raw, "weekly", week_start)
        except Exception:
            pass
    out = []
    for sign in ZODIAC_SIGNS:
        if sign.lower() in by_sign:
            out.append(by_sign[sign.lower()])
            continue
        pred = NO_PREDICTION_TEXT
        source = "seed"
        match = next((v for v in vedika_items if (v.get("zodiac_sign") or "").lower() == sign.lower()), None)
        if match and (match.get("prediction") or "").strip():
            pred = (match.get("prediction") or "").strip()
            source = "vedika"
        details_json = match.get("details") if match and isinstance(match.get("details"), dict) else None
        r = Rashifal(date=week_start, zodiac_sign=sign, period="weekly", prediction=pred, source=source, prediction_details=details_json)
        db.add(r)
        out.append(r)
    db.commit()
    for r in out:
        db.refresh(r)
    return out


async def _ensure_monthly_rashifal(db: Session, month_start: str, client: Optional[VedikaClient] = None) -> List[Rashifal]:
    """Ensure DB has monthly rashifal for all 12 signs. Vedika sandbox (UAT): GET monthly by sign; production: POST or seed."""
    existing = db.query(Rashifal).filter(Rashifal.date == month_start, Rashifal.period == "monthly").all()
    by_sign = {r.zodiac_sign.lower(): r for r in existing}
    if len(by_sign) >= 12:
        return list(existing)
    vedika_items: List[Dict[str, Any]] = []
    if client:
        try:
            if getattr(client, "_sandbox", False):
                for sign in ZODIAC_SIGNS:
                    data = await client.get_horoscope_monthly_by_sign(sign)
                    if data and isinstance(data, dict):
                        vedika_items.append(_normalize_sandbox_monthly_item(data))
            elif client.api_key:
                dt_iso = f"{month_start}T12:00:00+05:30"
                raw = await client.get_horoscope("monthly", dt_iso, _DEFAULT_LAT, _DEFAULT_LNG)
                vedika_items = _normalize_vedika_horoscope(raw, "monthly", month_start)
        except Exception:
            pass
    out = []
    for sign in ZODIAC_SIGNS:
        if sign.lower() in by_sign:
            out.append(by_sign[sign.lower()])
            continue
        pred = NO_PREDICTION_TEXT
        source = "seed"
        match = next((v for v in vedika_items if (v.get("zodiac_sign") or "").lower() == sign.lower()), None)
        if match and (match.get("prediction") or "").strip():
            pred = (match.get("prediction") or "").strip()
            source = "vedika"
        details_json = match.get("details") if match and isinstance(match.get("details"), dict) else None
        r = Rashifal(date=month_start, zodiac_sign=sign, period="monthly", prediction=pred, source=source, prediction_details=details_json)
        db.add(r)
        out.append(r)
    db.commit()
    for r in out:
        db.refresh(r)
    return out


async def _ensure_yearly_rashifal(db: Session, year_start: str, client: Optional[VedikaClient] = None) -> List[Rashifal]:
    """Ensure DB has yearly rashifal for all 12 signs. Uses Vedika yearly prediction where available; otherwise seeds."""
    existing = db.query(Rashifal).filter(Rashifal.date == year_start, Rashifal.period == "yearly").all()
    by_sign = {r.zodiac_sign.lower(): r for r in existing}
    if len(by_sign) >= 12:
        return list(existing)
    vedika_items: List[Dict[str, Any]] = []
    if client:
        try:
            dt_iso = f"{year_start}T12:00:00+05:30"
            raw = await client.get_horoscope_yearly(dt_iso, _DEFAULT_LAT, _DEFAULT_LNG)
            vedika_items = _normalize_vedika_horoscope(raw, "yearly", year_start)
        except Exception:
            pass
    out = []
    for sign in ZODIAC_SIGNS:
        if sign.lower() in by_sign:
            out.append(by_sign[sign.lower()])
            continue
        pred = NO_PREDICTION_TEXT
        source = "seed"
        match = next((v for v in vedika_items if (v.get("zodiac_sign") or "").lower() == sign.lower()), None)
        if match and (match.get("prediction") or "").strip():
            pred = (match.get("prediction") or "").strip()
            source = "vedika"
        details_json = match.get("details") if match and isinstance(match.get("details"), dict) else None
        r = Rashifal(date=year_start, zodiac_sign=sign, period="yearly", prediction=pred, source=source, prediction_details=details_json)
        db.add(r)
        out.append(r)
    db.commit()
    for r in out:
        db.refresh(r)
    return out


def _vedika_daily_to_item(vedika_data: Dict[str, Any]) -> RashifalItem:
    """Map Vedika sandbox GET /horoscope/daily response to RashifalItem."""
    pred = vedika_data.get("prediction") or {}
    if not isinstance(pred, dict):
        pred = {}
    sign_str = (vedika_data.get("sign") or "aries").strip()
    zodiac_sign = sign_str.title() if sign_str else "Aries"
    ln = pred.get("lucky_number")
    lc = pred.get("lucky_color")
    lt = pred.get("lucky_time")
    return RashifalItem(
        date=vedika_data.get("date") or _today_str(),
        zodiac_sign=zodiac_sign,
        period="daily",
        prediction=pred,
        source="vedika",
        lucky_number=str(ln) if ln is not None else None,
        lucky_color=str(lc) if lc is not None else None,
        lucky_time=str(lt) if lt is not None else None,
        planetary_positions=vedika_data.get("planetary_positions") if isinstance(vedika_data.get("planetary_positions"), dict) else None,
    )


def _save_vedika_daily_to_db(db: Session, vedika_data: Dict[str, Any], today: str) -> Optional[Rashifal]:
    """Save Vedika daily response into rashifals table. Upserts by date + zodiac_sign + period."""
    if not vedika_data or not isinstance(vedika_data, dict):
        return None
    pred = vedika_data.get("prediction") or {}
    if not isinstance(pred, dict):
        pred = {}
    sign_str = (vedika_data.get("sign") or "aries").strip()
    zodiac_sign = sign_str.title() if sign_str else "Aries"
    date_val = (vedika_data.get("date") or today).strip() or today
    if len(date_val) < 10:
        date_val = today
    general = (pred.get("general") or "").strip()
    prediction_summary = general or (pred.get("prediction") if isinstance(pred.get("prediction"), str) else "") or ""
    prediction_details = dict(pred)  # general, love, career, health, finance, lucky_number, lucky_color, lucky_time
    planetary = vedika_data.get("planetary_positions")
    if planetary is not None and not isinstance(planetary, dict):
        planetary = None
    try:
        existing = (
            db.query(Rashifal)
            .filter(
                Rashifal.date == date_val,
                Rashifal.zodiac_sign.ilike(zodiac_sign),
                Rashifal.period == "daily",
            )
            .first()
        )
        if existing:
            existing.prediction = prediction_summary
            existing.prediction_details = prediction_details
            existing.planetary_positions = planetary
            existing.source = "vedika"
            db.commit()
            db.refresh(existing)
            return existing
        r = Rashifal(
            date=date_val,
            zodiac_sign=zodiac_sign,
            period="daily",
            prediction=prediction_summary,
            prediction_details=prediction_details,
            planetary_positions=planetary,
            source="vedika",
        )
        db.add(r)
        db.commit()
        db.refresh(r)
        return r
    except Exception:
        db.rollback()
        raise


@router.get("/today", response_model=List[RashifalItem])
async def get_today_rashifal(
    sign: Optional[str] = Query(None, description="Filter by zodiac sign (e.g. Aries)"),
    db: Session = Depends(get_db),
    client: VedikaClient = Depends(get_vedika_client),
):
    """
    Today's rashifal (daily). Used when user clicks "Today".
    - First check DB: is today's data available for this sign?
    - If yes: return from table and show on front (same for new user or returning user).
    - If no: fetch from Vedika API, show on front, save in DB; next time data comes from table.
    """
    try:
        today = _today_str()
        sign_filter = (sign or "").strip() if sign is not None else ""

        # 1. Check DB for today's data (new or same user — always show from table when available)
        q = db.query(Rashifal).filter(Rashifal.date == today, Rashifal.period == "daily")
        if sign_filter:
            q = q.filter(Rashifal.zodiac_sign.ilike(sign_filter))
        rows = q.order_by(Rashifal.zodiac_sign).all()
        if rows:
            return [_rashifal_item(r) for r in rows]

        # 2. Not in DB: fetch from Vedika, save to DB, return (show on front)
        if sign_filter and getattr(client, "_sandbox", False):
            vedika_data = await client.get_horoscope_daily_by_sign(sign_filter)
            if vedika_data and isinstance(vedika_data, dict):
                row = _save_vedika_daily_to_db(db, vedika_data, today)
                if row:
                    return [_rashifal_item(row)]
                return [_vedika_daily_to_item(vedika_data)]
        if sign_filter and client.api_key and not getattr(client, "_sandbox", True):
            vedika_data = await client.get_horoscope_daily_production(sign_filter, today)
            if vedika_data and isinstance(vedika_data, dict):
                row = _save_vedika_daily_to_db(db, vedika_data, today)
                if row:
                    return [_rashifal_item(row)]
                return [_vedika_daily_to_item(vedika_data)]

        # 3. No sign or Vedika failed: ensure DB has all 12, then return from table
        await _ensure_today_rashifal(db, today, client)
        q = db.query(Rashifal).filter(Rashifal.date == today, Rashifal.period == "daily")
        if sign_filter:
            q = q.filter(Rashifal.zodiac_sign.ilike(sign_filter))
        rows = q.order_by(Rashifal.zodiac_sign).all()
        return [_rashifal_item(r) for r in rows]
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Rashifal today failed: {str(e)}")


@router.get("/weekly", response_model=WeeklyRashifalResponse)
async def get_weekly_rashifal(
    sign: Optional[str] = Query(None, description="Filter by zodiac sign (e.g. Aries)"),
    db: Session = Depends(get_db),
    client: VedikaClient = Depends(get_vedika_client),
):
    """Get weekly rashifal. First from DB; if not found, fetch from Vedika, save to DB, then return."""
    week_start = _week_start_str()
    week_end = _week_end_str(week_start)
    sign_filter = (sign or "").strip()
    q = db.query(Rashifal).filter(Rashifal.date == week_start, Rashifal.period == "weekly")
    if sign_filter:
        q = q.filter(Rashifal.zodiac_sign.ilike(sign_filter))
    rows = q.order_by(Rashifal.zodiac_sign).all()
    if rows:
        items = [_rashifal_item(r) for r in rows]
        return WeeklyRashifalResponse(week_start=week_start, week_end=week_end, items=items)
    await _ensure_weekly_rashifal(db, week_start, client)
    q = db.query(Rashifal).filter(Rashifal.date == week_start, Rashifal.period == "weekly")
    if sign_filter:
        q = q.filter(Rashifal.zodiac_sign.ilike(sign_filter))
    rows = q.order_by(Rashifal.zodiac_sign).all()
    items = [_rashifal_item(r) for r in rows]
    return WeeklyRashifalResponse(week_start=week_start, week_end=week_end, items=items)


@router.get("/monthly", response_model=MonthlyRashifalResponse)
async def get_monthly_rashifal(
    sign: Optional[str] = Query(None, description="Filter by zodiac sign (e.g. Aries)"),
    db: Session = Depends(get_db),
    client: VedikaClient = Depends(get_vedika_client),
):
    """Get monthly rashifal. First from DB; if not found, fetch from Vedika, save to DB, then return."""
    month_start = _month_start_str()
    month_end = _month_end_str(month_start)
    sign_filter = (sign or "").strip()
    q = db.query(Rashifal).filter(Rashifal.date == month_start, Rashifal.period == "monthly")
    if sign_filter:
        q = q.filter(Rashifal.zodiac_sign.ilike(sign_filter))
    rows = q.order_by(Rashifal.zodiac_sign).all()
    if rows:
        items = [_rashifal_item(r) for r in rows]
        return MonthlyRashifalResponse(month_start=month_start, month_end=month_end, items=items)
    await _ensure_monthly_rashifal(db, month_start, client)
    q = db.query(Rashifal).filter(Rashifal.date == month_start, Rashifal.period == "monthly")
    if sign_filter:
        q = q.filter(Rashifal.zodiac_sign.ilike(sign_filter))
    rows = q.order_by(Rashifal.zodiac_sign).all()
    items = [_rashifal_item(r) for r in rows]
    return MonthlyRashifalResponse(month_start=month_start, month_end=month_end, items=items)


@router.get("/yearly", response_model=YearlyRashifalResponse)
async def get_yearly_rashifal(
    sign: Optional[str] = Query(None, description="Filter by zodiac sign (e.g. Aries)"),
    db: Session = Depends(get_db),
    client: VedikaClient = Depends(get_vedika_client),
):
    """Get yearly rashifal. First from DB; if not found, fetch from Vedika, save to DB, then return."""
    year_start = _year_start_str()
    year_end = _year_end_str(year_start)
    sign_filter = (sign or "").strip()
    q = db.query(Rashifal).filter(Rashifal.date == year_start, Rashifal.period == "yearly")
    if sign_filter:
        q = q.filter(Rashifal.zodiac_sign.ilike(sign_filter))
    rows = q.order_by(Rashifal.zodiac_sign).all()
    if rows:
        items = [_rashifal_item(r) for r in rows]
        return YearlyRashifalResponse(year_start=year_start, year_end=year_end, items=items)
    await _ensure_yearly_rashifal(db, year_start, client)
    q = db.query(Rashifal).filter(Rashifal.date == year_start, Rashifal.period == "yearly")
    if sign_filter:
        q = q.filter(Rashifal.zodiac_sign.ilike(sign_filter))
    rows = q.order_by(Rashifal.zodiac_sign).all()
    items = [_rashifal_item(r) for r in rows]
    return YearlyRashifalResponse(year_start=year_start, year_end=year_end, items=items)


@router.get("/table")
async def get_rashifal_table(
    date_filter: Optional[str] = Query(None, description="Filter by date YYYY-MM-DD (default: today)"),
    period_filter: Optional[str] = Query(None, description="Filter by period: daily, weekly, monthly"),
    limit: int = Query(50, ge=1, le=200, description="Max rows to return"),
    db: Session = Depends(get_db),
):
    """Return rashifal rows from DB (verify data saved). No auth required for debugging."""
    q = db.query(Rashifal).order_by(Rashifal.date.desc(), Rashifal.zodiac_sign)
    if date_filter and date_filter.strip():
        q = q.filter(Rashifal.date == date_filter.strip())
    if period_filter and period_filter.strip():
        q = q.filter(Rashifal.period == period_filter.strip())
    rows = q.limit(limit).all()
    return {
        "count": len(rows),
        "date_filter": date_filter or None,
        "period_filter": period_filter or None,
        "rows": [
            {
                "id": r.id,
                "date": r.date,
                "zodiac_sign": r.zodiac_sign,
                "period": r.period,
                "source": r.source,
                "prediction": (r.prediction or "")[:200] + ("..." if (r.prediction or "") and len(r.prediction or "") > 200 else ""),
                "has_prediction_details": bool(getattr(r, "prediction_details", None)),
                "has_planetary_positions": bool(getattr(r, "planetary_positions", None)),
            }
            for r in rows
        ],
    }


@router.post("", response_model=RashifalItem)
async def save_rashifal(
    payload: RashifalRequest,
    db: Session = Depends(get_db),
):
    """Save or update rashifal for a sign/date/period. Used by admin or external sync."""
    day = (payload.date or _today_str()).strip() or _today_str()
    pred = (payload.prediction or "").strip() or NO_PREDICTION_TEXT
    existing = (
        db.query(Rashifal)
        .filter(
            Rashifal.date == day,
            Rashifal.zodiac_sign.ilike(payload.zodiac_sign.strip()),
            Rashifal.period == (payload.period or "daily"),
        )
        .first()
    )
    details_json = payload.details if isinstance(payload.details, dict) else None
    if existing:
        existing.prediction = pred
        existing.source = "api"
        if details_json is not None:
            existing.prediction_details = details_json
        db.commit()
        db.refresh(existing)
        return _rashifal_item(existing)
    r = Rashifal(
        date=day,
        zodiac_sign=payload.zodiac_sign.strip(),
        period=payload.period or "daily",
        prediction=pred,
        source="api",
        prediction_details=details_json,
    )
    db.add(r)
    db.commit()
    db.refresh(r)
    return _rashifal_item(r)
