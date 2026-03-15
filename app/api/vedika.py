"""Vedika Intelligence API integration - chart, compatibility, AI query."""

import asyncio
import re
from datetime import date
from typing import Optional
from fastapi import APIRouter, HTTPException, Depends, Query
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import ApiLog, Panchang
from ..services.vedika_client import VedikaClient, get_vedika_client
from ..schemas.vedika import (
    ChartRequest,
    CompatibilityRequest,
    AstrologyQueryRequest,
    AstrologyQueryByPlaceRequest,
    ChartWithAIRequest,
    PanchangRequest,
    MuhurtaRequest,
)

router = APIRouter()

# Approximate coords for common Indian places (fallback when geocoding not available)
_PLACE_COORDS = {
    "mumbai": (19.0760, 72.8777),
    "delhi": (28.6139, 77.2090),
    "chennai": (13.0827, 80.2707),
    "bangalore": (12.9716, 77.5946),
    "hyderabad": (17.3850, 78.4867),
    "kolkata": (22.5726, 88.3639),
    "pune": (18.5204, 73.8567),
    "ahmedabad": (23.0225, 72.5714),
    "jaipur": (26.9124, 75.7873),
    "lucknow": (26.8467, 80.9462),
    "kochi": (9.9312, 76.2673),
    "indore": (22.7196, 75.8577),
    "nagpur": (21.1458, 79.0882),
}


def _place_to_coords(place: str) -> tuple:
    """Return (lat, lng) for place. Uses lookup or Delhi default."""
    key = (place or "").strip().lower()
    for city, coords in _PLACE_COORDS.items():
        if city in key or key in city:
            return coords
    return (28.6139, 77.2090)  # Delhi default


@router.post("/chart", response_model=dict)
async def get_birth_chart(
    payload: ChartRequest,
    db: Session = Depends(get_db),
    client: VedikaClient = Depends(get_vedika_client),
):
    """Generate Vedic birth chart via Vedika API. Sandbox: no key. Production: VEDIKA_API_KEY required."""
    if not _can_call_vedika(client) and not payload.place_of_birth:
        raise HTTPException(
            status_code=400,
            detail="Provide place_of_birth or set VEDIKA_API_KEY for coordinates-based requests.",
        )

    try:
        if payload.latitude is not None and payload.longitude is not None:
            result = await client.get_chart_with_coords(
                date_of_birth=payload.date_of_birth,
                time_of_birth=payload.time_of_birth,
                latitude=payload.latitude,
                longitude=payload.longitude,
                timezone=payload.timezone or "+05:30",
                chart_type=payload.chart_type or "D1",
            )
        else:
            place = payload.place_of_birth or "Unknown"
            result = await client.get_chart(
                date_of_birth=payload.date_of_birth,
                time_of_birth=payload.time_of_birth,
                place_of_birth=place,
                chart_type=payload.chart_type or "D1",
            )
        log = ApiLog(api_type="chart", request_data=payload.model_dump(), response_data=result)
        db.add(log)
        db.commit()
        return result
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Vedika API error: {str(e)}")


@router.post("/compatibility", response_model=dict)
async def get_compatibility(
    payload: CompatibilityRequest,
    db: Session = Depends(get_db),
    client: VedikaClient = Depends(get_vedika_client),
):
    """Ashtakoota compatibility matching. Sandbox: no key. Production: VEDIKA_API_KEY required."""
    if not _can_call_vedika(client):
        raise HTTPException(
            status_code=400,
            detail="VEDIKA_API_KEY required for production. Set VEDIKA_USE_SANDBOX=true for UAT.",
        )
    def to_vedika_person(p):
        return {
            "dateOfBirth": p.date_of_birth,
            "timeOfBirth": p.time_of_birth,
            "placeOfBirth": p.place_of_birth,
        }

    try:
        result = await client.compatibility(
            person1=to_vedika_person(payload.person1),
            person2=to_vedika_person(payload.person2),
        )
        log = ApiLog(api_type="compatibility", request_data={"person1": payload.person1.model_dump(), "person2": payload.person2.model_dump()}, response_data=result)
        db.add(log)
        db.commit()
        return result
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Vedika API error: {str(e)}")


@router.post("/chart-with-ai", response_model=dict)
async def chart_with_ai(
    payload: ChartWithAIRequest,
    db: Session = Depends(get_db),
    client: VedikaClient = Depends(get_vedika_client),
):
    """Generate birth chart + AI astrology answer in one call."""
    if not _can_call_vedika(client):
        raise HTTPException(
            status_code=400,
            detail="VEDIKA_API_KEY required for production. Set VEDIKA_USE_SANDBOX=true for UAT.",
        )
    if payload.latitude is None or payload.longitude is None:
        raise HTTPException(
            status_code=400,
            detail="latitude and longitude required for AI query.",
        )

    try:
        place = payload.place_of_birth or "Unknown"
        chart_result = await client.get_chart(
            date_of_birth=payload.date_of_birth,
            time_of_birth=payload.time_of_birth,
            place_of_birth=place,
            chart_type="D1",
        )

        date_str = payload.date_of_birth.strip()
        time_str = (payload.time_of_birth or "00:00:00").strip()
        if re.match(r"\d{4}-\d{2}-\d{2}", date_str):
            datetime_str = f"{date_str}T{time_str}" if ":" in time_str else f"{date_str}T00:00:00"
        elif re.match(r"\d{2}-\d{2}-\d{4}", date_str):
            parts = date_str.split("-")
            datetime_str = f"{parts[2]}-{parts[1]}-{parts[0]}T{time_str}" if ":" in time_str else f"{parts[2]}-{parts[1]}-{parts[0]}T00:00:00"
        else:
            datetime_str = f"{date_str}T{time_str}" if ":" in time_str else f"{date_str}T00:00:00"

        birth_details = {
            "datetime": datetime_str,
            "latitude": payload.latitude,
            "longitude": payload.longitude,
            "timezone": payload.timezone or "+05:30",
        }
        ai_result = await client.astrology_query(
            question=payload.question,
            birth_details=birth_details,
            language=payload.language or "en",
        )

        out = {"chart": chart_result, "ai_response": ai_result}
        log = ApiLog(api_type="chart_with_ai", request_data=payload.model_dump(), response_data=out)
        db.add(log)
        db.commit()
        return out
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Vedika API error: {str(e)}")


@router.post("/astrology/query", response_model=dict)
async def astrology_query(
    payload: AstrologyQueryRequest,
    db: Session = Depends(get_db),
    client: VedikaClient = Depends(get_vedika_client),
):
    """AI-powered astrology question answering via Vedika API."""
    if not _can_call_vedika(client):
        raise HTTPException(
            status_code=400,
            detail="VEDIKA_API_KEY required for production. Set VEDIKA_USE_SANDBOX=true for UAT.",
        )
    try:
        result = await client.astrology_query(
            question=payload.question,
            birth_details=payload.birth_details.model_dump(),
            language=payload.language or "en",
        )
        log = ApiLog(api_type="astrology_query", request_data=payload.model_dump(), response_data=result)
        db.add(log)
        db.commit()
        return result
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Vedika API error: {str(e)}")


def _can_call_vedika(client: VedikaClient) -> bool:
    """True if we can call Vedika (sandbox needs no key, production needs api_key)."""
    return bool(client.api_key) or getattr(client, "_sandbox", False)


@router.post("/astrology/query-by-place", response_model=dict)
async def astrology_query_by_place(
    payload: AstrologyQueryByPlaceRequest,
    db: Session = Depends(get_db),
    client: VedikaClient = Depends(get_vedika_client),
):
    """AI astrology query using place_of_birth (mobile-friendly). Sandbox: no key. Production: VEDIKA_API_KEY required."""
    if not _can_call_vedika(client):
        raise HTTPException(
            status_code=400,
            detail="VEDIKA_API_KEY required for production. Set VEDIKA_USE_SANDBOX=true for UAT.",
        )
    lat, lng = _place_to_coords(payload.place_of_birth)
    date_str = payload.date_of_birth.strip()
    time_str = (payload.time_of_birth or "00:00:00").strip()
    if re.match(r"\d{4}-\d{2}-\d{2}", date_str):
        datetime_str = f"{date_str}T{time_str}" if ":" in time_str else f"{date_str}T00:00:00"
    elif re.match(r"\d{2}-\d{2}-\d{4}", date_str):
        parts = date_str.split("-")
        datetime_str = f"{parts[2]}-{parts[1]}-{parts[0]}T{time_str}" if ":" in time_str else f"{parts[2]}-{parts[1]}-{parts[0]}T00:00:00"
    else:
        datetime_str = f"{date_str}T{time_str}" if ":" in time_str else f"{date_str}T00:00:00"

    birth_details = {
        "datetime": datetime_str,
        "latitude": lat,
        "longitude": lng,
        "timezone": payload.timezone or "+05:30",
    }
    try:
        result = await client.astrology_query(
            question=payload.question,
            birth_details=birth_details,
            language=payload.language or "en",
        )
        log = ApiLog(
            api_type="astrology_query_by_place",
            request_data=payload.model_dump(),
            response_data=result,
        )
        db.add(log)
        db.commit()
        return result
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Vedika API error: {str(e)}")


def _empty_muhurta(start_date: str, end_date: str) -> dict:
    """Return empty muhurta when Vedika API unavailable or not configured."""
    return {
        "success": True,
        "data": {
            "activity": "marriage",
            "searchRange": {"start": start_date, "end": end_date},
            "muhurtas": [],
            "inauspiciousPeriods": [],
        },
    }


@router.post("/muhurta", response_model=dict)
async def get_muhurta(
    payload: MuhurtaRequest,
    db: Session = Depends(get_db),
    client: VedikaClient = Depends(get_vedika_client),
):
    """Get auspicious muhurta timings for an activity (marriage, travel, etc.)."""
    lat, lng = (
        (payload.latitude, payload.longitude)
        if payload.latitude is not None and payload.longitude is not None
        else _place_to_coords(payload.place_of_birth or "Delhi")
    )
    if not _can_call_vedika(client):
        return _empty_muhurta(payload.start_date, payload.end_date)
    try:
        result = await client.muhurta(
            activity=payload.activity,
            start_date=payload.start_date,
            end_date=payload.end_date,
            latitude=lat,
            longitude=lng,
            timezone=payload.timezone or "Asia/Kolkata",
            birth_nakshatra=payload.birth_nakshatra,
            max_results=payload.max_results or 10,
        )
        try:
            log = ApiLog(api_type="muhurta", request_data=payload.model_dump(), response_data=result)
            db.add(log)
            db.commit()
        except Exception:
            pass
        return result
    except Exception as e:
        return _empty_muhurta(payload.start_date, payload.end_date)


@router.get("/panchang", response_model=dict)
async def get_panchang_get(
    date_param: Optional[str] = Query(None, description="Date YYYY-MM-DD (default: today)"),
    db: Session = Depends(get_db),
    client: VedikaClient = Depends(get_vedika_client),
):
    """Get panchang for a date. First from DB; if not found, fetch from Vedika, save to DB, then return."""
    today = date.today().isoformat()
    date_str = (date_param or today).strip() or today
    if len(date_str) < 10:
        date_str = today
    # 1. Check DB first
    row = db.query(Panchang).filter(Panchang.date == date_str).first()
    if row and row.data:
        out = dict(row.data) if isinstance(row.data, dict) else row.data
        if row.location and isinstance(out, dict):
            out["location"] = row.location
        if isinstance(out, dict) and "date" not in out:
            out["date"] = date_str
        return out
    # 2. Fetch from Vedika, save to DB, return
    try:
        result = await client.get_panchang_by_date(date_str)
        if result is None:
            raise HTTPException(status_code=502, detail="Vedika Panchang API unavailable")
        location = result.get("location") if isinstance(result, dict) else None
        try:
            existing = db.query(Panchang).filter(Panchang.date == date_str).first()
            if existing:
                existing.data = result
                existing.location = location
                existing.source = "vedika"
                db.commit()
                db.refresh(existing)
            else:
                p = Panchang(date=date_str, location=location, data=result, source="vedika")
                db.add(p)
                db.commit()
                db.refresh(p)
        except Exception:
            db.rollback()
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Vedika Panchang error: {str(e)}")


@router.get("/panchang/extended", response_model=dict)
async def get_panchang_extended(
    date_param: Optional[str] = Query(None, description="Date YYYY-MM-DD (default: today)"),
    db: Session = Depends(get_db),
    client: VedikaClient = Depends(get_vedika_client),
):
    """Panchang + Ritu, Solstice, Anandadi Yoga, Auspicious Yoga, Gowri Nalla Neram, Disha Shool, Planet Transit (production)."""
    today = date.today().isoformat()
    date_str = (date_param or today).strip() or today
    if len(date_str) < 10:
        date_str = today
    # Panchang (from DB or Vedika)
    row = db.query(Panchang).filter(Panchang.date == date_str).first()
    if row and row.data:
        panchang_data = dict(row.data) if isinstance(row.data, dict) else row.data
        if row.location and isinstance(panchang_data, dict):
            panchang_data["location"] = row.location
    else:
        try:
            panchang_data = await client.get_panchang_by_date(date_str) or {}
        except Exception:
            panchang_data = {}
    out = {"panchang": panchang_data, "date": date_str}
    if not getattr(client, "_sandbox", False) and client.api_key:
        ritu, solstice, anandadi, auspicious, gowri, disha, transit = await asyncio.gather(
            client.get_ritu(date_str),
            client.get_solstice(date_str),
            client.get_anandadi_yoga(date_str),
            client.get_auspicious_yoga(date_str),
            client.get_gowri_nalla_neram(date_str),
            client.get_disha_shool(date_str),
            client.get_planet_transit(date_str),
        )
        out["ritu"] = ritu
        out["solstice"] = solstice
        out["anandadi_yoga"] = anandadi
        out["auspicious_yoga"] = auspicious
        out["gowri_nalla_neram"] = gowri
        out["disha_shool"] = disha
        out["planet_transit"] = transit
    else:
        out["ritu"] = out["solstice"] = out["anandadi_yoga"] = out["auspicious_yoga"] = None
        out["gowri_nalla_neram"] = out["disha_shool"] = out["planet_transit"] = None
    return out


@router.get("/muhurta", response_model=dict)
async def get_muhurta(
    date_param: Optional[str] = Query(None, description="Date YYYY-MM-DD (default: today)"),
    latitude: Optional[float] = Query(28.6139, description="Latitude"),
    longitude: Optional[float] = Query(77.209, description="Longitude"),
    timezone: Optional[float] = Query(5.5, description="Timezone offset (e.g. 5.5 for IST)"),
    client: VedikaClient = Depends(get_vedika_client),
):
    """Get muhurta-related data: choghadiya, hora, rahu-kaal, gulika-kaal, yamaghanta, abhijit-muhurta, brahma-muhurta, durmuhurta, muhurta, shubh-muhurta (production v2 GET)."""
    today = date.today().isoformat()
    date_str = (date_param or today).strip() or today
    if len(date_str) < 10:
        date_str = today
    lat = latitude if latitude is not None else 28.6139
    lng = longitude if longitude is not None else 77.209
    tz = timezone if timezone is not None else 5.5
    out = {"date": date_str, "latitude": lat, "longitude": lng, "timezone": tz}
    if getattr(client, "_sandbox", False) or not client.api_key:
        for key in (
            "choghadiya", "hora", "rahu_kaal", "gulika_kaal", "yamaghanta",
            "abhijit_muhurta", "brahma_muhurta", "durmuhurta", "muhurta", "shubh_muhurta",
        ):
            out[key] = None
        return out
    try:
        (
            choghadiya, hora, rahu_kaal, gulika_kaal, yamaghanta,
            abhijit_muhurta, brahma_muhurta, durmuhurta, muhurta, shubh_muhurta,
        ) = await asyncio.gather(
            client.get_choghadiya(date_str, lat, lng, tz),
            client.get_hora(date_str, lat, lng, tz),
            client.get_rahu_kaal(date_str, lat, lng, tz),
            client.get_gulika_kaal(date_str, lat, lng, tz),
            client.get_yamaghanta(date_str, lat, lng, tz),
            client.get_abhijit_muhurta_v2(date_str, lat, lng, tz),
            client.get_brahma_muhurta(date_str, lat, lng, tz),
            client.get_durmuhurta(date_str, lat, lng, tz),
            client.get_muhurta(date_str, lat, lng, tz),
            client.get_shubh_muhurta(date_str, lat, lng, tz),
        )
        out["choghadiya"] = choghadiya
        out["hora"] = hora
        out["rahu_kaal"] = rahu_kaal
        out["gulika_kaal"] = gulika_kaal
        out["yamaghanta"] = yamaghanta
        out["abhijit_muhurta"] = abhijit_muhurta
        out["brahma_muhurta"] = brahma_muhurta
        out["durmuhurta"] = durmuhurta
        out["muhurta"] = muhurta
        out["shubh_muhurta"] = shubh_muhurta
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Muhurta API error: {str(e)}")
    return out


@router.post("/panchang", response_model=dict)
async def get_panchang(
    payload: PanchangRequest,
    db: Session = Depends(get_db),
    client: VedikaClient = Depends(get_vedika_client),
):
    """Get panchang for a date and place. Sandbox: no key. Production: VEDIKA_API_KEY required."""
    if not _can_call_vedika(client):
        raise HTTPException(
            status_code=400,
            detail="VEDIKA_API_KEY required for production. Set VEDIKA_USE_SANDBOX=true for UAT.",
        )
    from datetime import datetime, timezone, timedelta
    tz = timezone(timedelta(hours=5, minutes=30))
    today = datetime.now(tz).strftime("%Y-%m-%d")
    date_str = (payload.date or today).strip()
    time_str = (payload.time or "12:00:00").strip()
    if re.match(r"\d{4}-\d{2}-\d{2}", date_str):
        datetime_iso = f"{date_str}T{time_str}+05:30"
    elif re.match(r"\d{2}-\d{2}-\d{4}", date_str):
        parts = date_str.split("-")
        datetime_iso = f"{parts[2]}-{parts[1]}-{parts[0]}T{time_str}+05:30"
    else:
        datetime_iso = f"{date_str}T{time_str}+05:30"
    lat, lng = (payload.latitude, payload.longitude) if payload.latitude is not None and payload.longitude is not None else _place_to_coords(payload.place_of_birth or "Delhi")
    try:
        result = await client.panchang(datetime_str=datetime_iso, latitude=lat, longitude=lng)
        try:
            log = ApiLog(api_type="panchang", request_data=payload.model_dump(), response_data=result)
            db.add(log)
            db.commit()
        except Exception:
            pass
        return result
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Vedika Panchang API error: {str(e)}")


@router.get("/config", response_model=dict)
async def vedika_config(client: VedikaClient = Depends(get_vedika_client)):
    """Show effective Vedika config (UAT vs Production). No API key exposed."""
    sandbox = getattr(client, "_sandbox", False)
    return {
        "base_url": client.base_url,
        "sandbox": sandbox,
        "mode": "uat" if sandbox else "production",
        "has_api_key": bool(client.api_key),
    }


@router.get("/health", response_model=dict)
async def vedika_health(client: VedikaClient = Depends(get_vedika_client)):
    """Check Vedika API connectivity."""
    try:
        return await client.health()
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Vedika API unreachable: {str(e)}")
