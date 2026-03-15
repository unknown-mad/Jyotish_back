"""Vedika Intelligence API client - https://vedika.io/docs"""

from datetime import date as date_type
import httpx
from typing import Any, Optional

from ..config import settings

SANDBOX = "sandbox"


class VedikaClient:
    """Client for Vedika Intelligence Platform API."""

    def __init__(
        self,
        base_url: Optional[str] = None,
        api_key: Optional[str] = None,
        timeout: float = 30.0,
    ):
        self.base_url = (base_url or settings.VEDIKA_BASE_URL).rstrip("/")
        self.api_key = api_key or settings.VEDIKA_API_KEY
        self.timeout = timeout
        self._sandbox = SANDBOX in self.base_url or getattr(settings, "VEDIKA_USE_SANDBOX", False)

    def _headers(self) -> dict:
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["x-api-key"] = self.api_key
        return headers

    async def _post(self, path: str, payload: dict) -> dict:
        url = f"{self.base_url}{path}"
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.post(url, json=payload, headers=self._headers())
            resp.raise_for_status()
            return resp.json()

    async def _get(self, path: str, params: Optional[dict] = None) -> dict:
        url = f"{self.base_url}{path}"
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.get(url, params=params or {}, headers=self._headers())
            resp.raise_for_status()
            return resp.json()

    def _norm_date(self, d: str) -> str:
        """Normalize date to YYYY-MM-DD."""
        if not d:
            return d
        s = d.strip()
        if len(s) >= 10 and s[2] == "-" and s[5] == "-":  # DD-MM-YYYY
            p = s.split("-")
            return f"{p[2]}-{p[1]}-{p[0]}"
        return s

    def _norm_time(self, t: str) -> str:
        """Normalize time to HH:MM (24h)."""
        if not t:
            return "00:00"
        s = (t or "00:00:00").strip()
        parts = s.split(":")
        h, m = parts[0], parts[1] if len(parts) > 1 else "00"
        return f"{h.zfill(2)}:{m}"

    async def get_chart(
        self,
        date_of_birth: str,
        time_of_birth: str,
        place_of_birth: str,
        chart_type: str = "D1",
    ) -> dict:
        """Generate birth chart (planetary positions, houses, yogas, doshas)."""
        if self._sandbox:
            # Sandbox: POST /kundali/birth-chart expects date, time, place or lat/lng
            payload = {
                "date": self._norm_date(date_of_birth),
                "time": self._norm_time(time_of_birth),
                "placeOfBirth": place_of_birth,
                "place": place_of_birth,
            }
            out = await self._post("/kundali/birth-chart", payload)
            return self._sandbox_chart_response(out)
        payload = {
            "dateOfBirth": date_of_birth,
            "timeOfBirth": time_of_birth,
            "placeOfBirth": place_of_birth,
            "chartType": chart_type,
        }
        return await self._post("/api/v1/chart", payload)

    def _sandbox_chart_response(self, data: dict) -> dict:
        """Normalize sandbox chart response to production-like format."""
        if isinstance(data, dict) and "data" in data:
            return data["data"]
        if isinstance(data, dict) and "birthChart" in data:
            bc = data["birthChart"]
            planets = bc.get("planets", [])
            return {"planets": planets, "planetPositions": planets, **bc}
        return data if isinstance(data, dict) else {}

    async def get_chart_with_coords(
        self,
        date_of_birth: str,
        time_of_birth: str,
        latitude: float,
        longitude: float,
        timezone: str = "+05:30",
        chart_type: str = "D1",
    ) -> dict:
        """Generate birth chart with lat/lng/timezone for precision."""
        if self._sandbox:
            payload = {
                "date": self._norm_date(date_of_birth),
                "time": self._norm_time(time_of_birth),
                "latitude": latitude,
                "longitude": longitude,
            }
            out = await self._post("/kundali/birth-chart", payload)
            return self._sandbox_chart_response(out)
        payload = {
            "dateOfBirth": date_of_birth,
            "timeOfBirth": time_of_birth,
            "latitude": latitude,
            "longitude": longitude,
            "timezone": timezone,
            "chartType": chart_type,
        }
        return await self._post("/api/v1/chart", payload)

    async def compatibility(
        self,
        person1: dict,
        person2: dict,
    ) -> dict:
        """
        Ashtakoota compatibility matching between two birth charts.
        UAT: POST https://api.vedika.io/sandbox/kundali/match
        Production: POST /api/v1/compatibility
        person1/person2: { dateOfBirth, timeOfBirth, placeOfBirth } or snake_case equivalents.
        """
        if self._sandbox:
            # UAT: POST /kundali/match (base_url = https://api.vedika.io/sandbox)
            payload = {"person1": person1, "person2": person2}
            out = await self._post("/kundali/match", payload)
            return self._sandbox_compat_response(out)
        payload = {"person1": person1, "person2": person2}
        return await self._post("/api/v1/compatibility", payload)

    def _sandbox_compat_response(self, data: dict) -> dict:
        """Normalize sandbox kundali/match response to a consistent dict (unwrap data, preserve gunaMilan/score/report)."""
        if not isinstance(data, dict):
            return {}
        if data.get("success") is True and isinstance(data.get("data"), dict):
            return data["data"]
        if "data" in data:
            return data["data"]
        return data

    def _matching_payload(self, person1: dict, person2: dict) -> dict:
        """Payload for v2 astrology matching endpoints: person1, person2 with birth details."""
        return {"person1": person1, "person2": person2}

    def _unwrap_data(self, out: dict) -> dict:
        """Unwrap Vedika response { success, data } to data."""
        if isinstance(out, dict) and out.get("success") and isinstance(out.get("data"), dict):
            return out["data"]
        if isinstance(out, dict) and "data" in out:
            return out["data"]
        return out if isinstance(out, dict) else {}

    async def guna_milan(self, person1: dict, person2: dict) -> Optional[dict]:
        """Production: POST https://api.vedika.io/v2/astrology/guna-milan"""
        if self._sandbox:
            return None
        try:
            out = await self._post("/v2/astrology/guna-milan", self._matching_payload(person1, person2))
            return self._unwrap_data(out)
        except Exception:
            return None

    async def nakshatra_porutham(self, person1: dict, person2: dict) -> Optional[dict]:
        """Production: POST https://api.vedika.io/v2/astrology/nakshatra-porutham"""
        if self._sandbox:
            return None
        try:
            out = await self._post("/v2/astrology/nakshatra-porutham", self._matching_payload(person1, person2))
            return self._unwrap_data(out)
        except Exception:
            return None

    async def ashtakoot_match(self, person1: dict, person2: dict) -> Optional[dict]:
        """Production: POST https://api.vedika.io/v2/astrology/ashtakoot-match"""
        if self._sandbox:
            return None
        try:
            out = await self._post("/v2/astrology/ashtakoot-match", self._matching_payload(person1, person2))
            return self._unwrap_data(out)
        except Exception:
            return None

    async def astrology_query(
        self,
        question: str,
        birth_details: dict,
        language: str = "en",
    ) -> dict:
        """AI-powered astrology question answering."""
        path = "/chat/ask" if self._sandbox else "/api/v1/astrology/query"
        payload = {
            "question": question,
            "birthDetails": birth_details,
            "language": language,
        }
        out = await self._post(path, payload)
        if self._sandbox and isinstance(out, dict):
            return self._sandbox_ai_response(out)
        return out

    def _sandbox_ai_response(self, data: dict) -> dict:
        """Normalize sandbox chat/ask response to production-like format."""
        pred = data.get("response") or data.get("prediction")
        if pred is not None:
            return {"data": {"prediction": pred, "answer": pred}, "prediction": pred, **data}
        if "data" in data:
            return data
        return data

    async def muhurta(
        self,
        activity: str,
        start_date: str,
        end_date: str,
        latitude: float,
        longitude: float,
        timezone: str = "Asia/Kolkata",
        birth_nakshatra: Optional[str] = None,
        max_results: int = 10,
    ) -> dict:
        """Get auspicious muhurta timings for an activity."""
        path = "/muhurta/find" if self._sandbox else "/v2/astrology/muhurta"
        payload = {
            "activity": activity,
            "startDate": start_date,
            "endDate": end_date,
            "latitude": latitude,
            "longitude": longitude,
            "timezone": timezone,
        }
        if birth_nakshatra:
            payload["birthNakshatra"] = birth_nakshatra
        if max_results:
            payload["maxResults"] = max_results
        return await self._post(path, payload)

    async def panchang(
        self,
        datetime_str: str,
        latitude: float,
        longitude: float,
    ) -> dict:
        """Get panchang (tithi, nakshatra, yoga, karana, etc.) for a date and place."""
        if self._sandbox:
            date_part = (datetime_str or "").split("T")[0][:10] if datetime_str else ""
            path = f"/panchang/{date_part}" if date_part and len(date_part) >= 10 else "/panchang/today"
            out = await self._get(path)
            return out.get("data", out) if isinstance(out, dict) else out
        payload = {
            "datetime": datetime_str,
            "latitude": latitude,
            "longitude": longitude,
        }
        return await self._post("/v2/astrology/panchang", payload)

    def _v2_datetime_payload(self, date_str: str, latitude: float = 28.6139, longitude: float = 77.2090) -> dict:
        """Build payload for v2 astrology endpoints: datetime (noon IST), latitude, longitude."""
        d = (date_str or "").strip() or date_type.today().isoformat()
        if len(d) < 10:
            d = date_type.today().isoformat()
        return {
            "datetime": f"{d}T12:00:00+05:30",
            "latitude": latitude,
            "longitude": longitude,
        }

    async def _v2_astrology_post(self, path: str, date_str: str, latitude: float = 28.6139, longitude: float = 77.2090) -> Optional[dict]:
        """POST to v2/astrology/{path}; returns unwrapped data or None."""
        if self._sandbox:
            return None
        try:
            payload = self._v2_datetime_payload(date_str, latitude, longitude)
            out = await self._post(f"/v2/astrology/{path}", payload)
            if isinstance(out, dict) and out.get("success") and isinstance(out.get("data"), dict):
                return out["data"]
            if isinstance(out, dict) and "data" in out:
                return out["data"]
            return out if isinstance(out, dict) else {}
        except Exception:
            return None

    async def get_ritu(self, date_str: str, latitude: float = 28.6139, longitude: float = 77.2090) -> Optional[dict]:
        """Production: POST /v2/astrology/ritu"""
        return await self._v2_astrology_post("ritu", date_str, latitude, longitude)

    async def get_solstice(self, date_str: str, latitude: float = 28.6139, longitude: float = 77.2090) -> Optional[dict]:
        """Production: POST /v2/astrology/solstice"""
        return await self._v2_astrology_post("solstice", date_str, latitude, longitude)

    async def get_anandadi_yoga(self, date_str: str, latitude: float = 28.6139, longitude: float = 77.2090) -> Optional[dict]:
        """Production: POST /v2/astrology/anandadi-yoga"""
        return await self._v2_astrology_post("anandadi-yoga", date_str, latitude, longitude)

    async def get_auspicious_yoga(self, date_str: str, latitude: float = 28.6139, longitude: float = 77.2090) -> Optional[dict]:
        """Production: POST /v2/astrology/auspicious-yoga"""
        return await self._v2_astrology_post("auspicious-yoga", date_str, latitude, longitude)

    async def get_gowri_nalla_neram(self, date_str: str, latitude: float = 28.6139, longitude: float = 77.2090) -> Optional[dict]:
        """Production: POST /v2/astrology/gowri-nalla-neram"""
        return await self._v2_astrology_post("gowri-nalla-neram", date_str, latitude, longitude)

    async def get_disha_shool(self, date_str: str, latitude: float = 28.6139, longitude: float = 77.2090) -> Optional[dict]:
        """Production: POST /v2/astrology/disha-shool"""
        return await self._v2_astrology_post("disha-shool", date_str, latitude, longitude)

    async def get_planet_transit(self, date_str: str, latitude: float = 28.6139, longitude: float = 77.2090) -> Optional[dict]:
        """Production: POST /v2/astrology/planet-transit"""
        return await self._v2_astrology_post("planet-transit", date_str, latitude, longitude)

    def _v2_muhurta_params(
        self,
        date_str: str,
        latitude: float = 28.6139,
        longitude: float = 77.2090,
        timezone: float = 5.5,
    ) -> dict:
        """Query params for v2 astrology GET muhurta endpoints: date, latitude, longitude, timezone."""
        d = (date_str or "").strip() or date_type.today().isoformat()
        if len(d) < 10:
            d = date_type.today().isoformat()
        return {
            "date": d,
            "latitude": latitude,
            "longitude": longitude,
            "timezone": timezone,
        }

    async def _v2_astrology_get(
        self,
        path: str,
        date_str: str,
        latitude: float = 28.6139,
        longitude: float = 77.2090,
        timezone: float = 5.5,
    ) -> Optional[dict]:
        """GET v2/astrology/{path} with date, lat, long, timezone. Returns data or None."""
        if self._sandbox:
            return None
        try:
            params = self._v2_muhurta_params(date_str, latitude, longitude, timezone)
            out = await self._get(f"/v2/astrology/{path}", params=params)
            if isinstance(out, dict) and out.get("success") and isinstance(out.get("data"), dict):
                return out["data"]
            if isinstance(out, dict) and "data" in out:
                return out["data"]
            return out if isinstance(out, dict) else {}
        except Exception:
            return None

    async def get_choghadiya(
        self,
        date_str: str,
        latitude: float = 28.6139,
        longitude: float = 77.2090,
        timezone: float = 5.5,
    ) -> Optional[dict]:
        """GET /v2/astrology/choghadiya"""
        return await self._v2_astrology_get("choghadiya", date_str, latitude, longitude, timezone)

    async def get_hora(
        self,
        date_str: str,
        latitude: float = 28.6139,
        longitude: float = 77.2090,
        timezone: float = 5.5,
    ) -> Optional[dict]:
        """GET /v2/astrology/hora"""
        return await self._v2_astrology_get("hora", date_str, latitude, longitude, timezone)

    async def get_rahu_kaal(
        self,
        date_str: str,
        latitude: float = 28.6139,
        longitude: float = 77.2090,
        timezone: float = 5.5,
    ) -> Optional[dict]:
        """GET /v2/astrology/rahu-kaal"""
        return await self._v2_astrology_get("rahu-kaal", date_str, latitude, longitude, timezone)

    async def get_gulika_kaal(
        self,
        date_str: str,
        latitude: float = 28.6139,
        longitude: float = 77.2090,
        timezone: float = 5.5,
    ) -> Optional[dict]:
        """GET /v2/astrology/gulika-kaal"""
        return await self._v2_astrology_get("gulika-kaal", date_str, latitude, longitude, timezone)

    async def get_yamaghanta(
        self,
        date_str: str,
        latitude: float = 28.6139,
        longitude: float = 77.2090,
        timezone: float = 5.5,
    ) -> Optional[dict]:
        """GET /v2/astrology/yamaghanta"""
        return await self._v2_astrology_get("yamaghanta", date_str, latitude, longitude, timezone)

    async def get_abhijit_muhurta_v2(
        self,
        date_str: str,
        latitude: float = 28.6139,
        longitude: float = 77.2090,
        timezone: float = 5.5,
    ) -> Optional[dict]:
        """GET /v2/astrology/abhijit-muhurta"""
        return await self._v2_astrology_get("abhijit-muhurta", date_str, latitude, longitude, timezone)

    async def get_brahma_muhurta(
        self,
        date_str: str,
        latitude: float = 28.6139,
        longitude: float = 77.2090,
        timezone: float = 5.5,
    ) -> Optional[dict]:
        """GET /v2/astrology/brahma-muhurta"""
        return await self._v2_astrology_get("brahma-muhurta", date_str, latitude, longitude, timezone)

    async def get_durmuhurta(
        self,
        date_str: str,
        latitude: float = 28.6139,
        longitude: float = 77.2090,
        timezone: float = 5.5,
    ) -> Optional[dict]:
        """GET /v2/astrology/durmuhurta"""
        return await self._v2_astrology_get("durmuhurta", date_str, latitude, longitude, timezone)

    async def get_muhurta(
        self,
        date_str: str,
        latitude: float = 28.6139,
        longitude: float = 77.2090,
        timezone: float = 5.5,
    ) -> Optional[dict]:
        """GET /v2/astrology/muhurta (with date, lat, long, timezone if supported)."""
        return await self._v2_astrology_get("muhurta", date_str, latitude, longitude, timezone)

    async def get_shubh_muhurta(
        self,
        date_str: str,
        latitude: float = 28.6139,
        longitude: float = 77.2090,
        timezone: float = 5.5,
    ) -> Optional[dict]:
        """GET /v2/astrology/shubh-muhurta"""
        return await self._v2_astrology_get("shubh-muhurta", date_str, latitude, longitude, timezone)

    async def get_panchang_by_date(self, date_str: Optional[str] = None) -> Optional[dict]:
        """
        GET panchang for a date. Works in both UAT and Production.
        UAT: GET /panchang/today or /panchang/YYYY-MM-DD (https://api.vedika.io/sandbox/panchang/today)
        Production: GET /v2/astrology/panchang/today or /v2/astrology/panchang/YYYY-MM-DD
        Returns data dict: date, location, tithi, nakshatra, yoga, karana, vara, sunrise, sunset, etc.
        """
        date_val = (date_str or "").strip()
        if not date_val or len(date_val) < 10:
            date_val = date_type.today().isoformat()
        if self._sandbox:
            path = "/panchang/today" if date_val == date_type.today().isoformat() else f"/panchang/{date_val}"
        else:
            path = "/v2/astrology/panchang/today" if date_val == date_type.today().isoformat() else f"/v2/astrology/panchang/{date_val}"
        try:
            out = await self._get(path)
            if isinstance(out, dict) and out.get("success") and isinstance(out.get("data"), dict):
                return out["data"]
            if isinstance(out, dict) and "data" in out:
                return out["data"]
            return out if isinstance(out, dict) else {}
        except Exception:
            return None

    async def health(self) -> dict:
        """Check Vedika API health."""
        path = "/health" if self._sandbox else "/api/v1/health"
        return await self._get(path)

    async def get_horoscope_daily_by_sign(self, sign: str) -> Optional[dict]:
        """
        Sandbox only: GET daily horoscope by sign.
        https://api.vedika.io/sandbox/horoscope/daily?sign=aries
        Returns data dict: { sign, date, prediction: { general, love, career, health, finance, lucky_* }, planetary_positions }.
        """
        if not self._sandbox:
            return None
        sign_clean = (sign or "aries").strip().lower()
        try:
            out = await self._get("/horoscope/daily", params={"sign": sign_clean})
            if isinstance(out, dict) and out.get("success") and isinstance(out.get("data"), dict):
                return out["data"]
            if isinstance(out, dict) and "data" in out:
                return out["data"]
            return out if isinstance(out, dict) else None
        except Exception:
            return None

    async def get_horoscope_weekly_by_sign(self, sign: str) -> Optional[dict]:
        """
        Sandbox (UAT) only: GET weekly horoscope by sign.
        https://api.vedika.io/sandbox/horoscope/weekly?sign=aries
        Returns data dict: { sign, week_start, prediction: { overview, love, career, health, advice }, daily_ratings }.
        """
        if not self._sandbox:
            return None
        sign_clean = (sign or "aries").strip().lower()
        try:
            out = await self._get("/horoscope/weekly", params={"sign": sign_clean})
            if isinstance(out, dict) and out.get("success") and isinstance(out.get("data"), dict):
                return out["data"]
            if isinstance(out, dict) and "data" in out:
                return out["data"]
            return out if isinstance(out, dict) else None
        except Exception:
            return None

    async def get_horoscope_monthly_by_sign(self, sign: str) -> Optional[dict]:
        """
        Sandbox (UAT) only: GET monthly horoscope by sign.
        https://api.vedika.io/sandbox/horoscope/monthly?sign=aries
        Returns data dict: { sign, month, year, prediction: { overview, key_dates[], focus_areas[] } }.
        """
        if not self._sandbox:
            return None
        sign_clean = (sign or "aries").strip().lower()
        try:
            out = await self._get("/horoscope/monthly", params={"sign": sign_clean})
            if isinstance(out, dict) and out.get("success") and isinstance(out.get("data"), dict):
                return out["data"]
            if isinstance(out, dict) and "data" in out:
                return out["data"]
            return out if isinstance(out, dict) else None
        except Exception:
            return None

    async def get_horoscope_daily_production(
        self,
        sign: str,
        date_str: Optional[str] = None,
        latitude: float = 28.6139,
        longitude: float = 77.2090,
    ) -> Optional[dict]:
        """
        Production: POST /v2/astrology/prediction/daily
        https://api.vedika.io/v2/astrology/prediction/daily
        Requires VEDIKA_API_KEY. Returns data dict with sign, date, prediction, planetary_positions.
        Uses datetime (date noon IST) + latitude/longitude for request; sign used to filter or request.
        """
        if self._sandbox or not self.api_key:
            return None
        d = date_str or date_type.today().isoformat()
        dt_iso = f"{d}T12:00:00+05:30"
        try:
            # Production v2 prediction/daily: try sign+date in body; fallback to datetime+lat+lng
            payload = {
                "datetime": dt_iso,
                "latitude": latitude,
                "longitude": longitude,
            }
            out = await self._post("/v2/astrology/prediction/daily", payload)
            if isinstance(out, dict) and out.get("success") and isinstance(out.get("data"), dict):
                data = out["data"]
                # If response is per-sign, extract requested sign; else return as-is
                req_sign = (sign or "aries").strip().lower()
                if isinstance(data.get("sign"), str) and data.get("sign", "").lower() == req_sign:
                    return data
                if isinstance(data.get("prediction"), dict):
                    return {
                        "sign": req_sign,
                        "date": data.get("date") or d,
                        "prediction": data.get("prediction"),
                        "planetary_positions": data.get("planetary_positions"),
                    }
                return data
            if isinstance(out, dict) and "data" in out:
                return out["data"]
            return out if isinstance(out, dict) else None
        except Exception:
            return None

    async def get_horoscope(
        self,
        period: str,
        datetime_iso: str,
        latitude: float,
        longitude: float,
    ) -> dict:
        """
        Vedika horoscope API - daily, weekly, or monthly predictions.
        POST /v2/astrology/horoscope/{daily|weekly|monthly}
        Request: datetime (ISO 8601), latitude, longitude.
        """
        period = (period or "daily").strip().lower()
        if period not in ("daily", "weekly", "monthly"):
            period = "daily"
        if self._sandbox:
            path = f"/horoscope/{period}"
            payload = {
                "datetime": datetime_iso,
                "latitude": latitude,
                "longitude": longitude,
            }
            out = await self._post(path, payload)
            return out.get("data", out) if isinstance(out, dict) else out
        path = f"/v2/astrology/horoscope/{period}"
        payload = {
            "datetime": datetime_iso,
            "latitude": latitude,
            "longitude": longitude,
        }
        out = await self._post(path, payload)
        if isinstance(out, dict) and "data" in out:
            return out["data"]
        return out if isinstance(out, dict) else {}

    async def get_horoscope_yearly(
        self,
        datetime_iso: str,
        latitude: float,
        longitude: float,
    ) -> dict:
        """
        Yearly horoscope prediction.
        Production: POST /v2/astrology/prediction/yearly
        Sandbox: not officially documented; we fall back to monthly-style /horoscope/monthly if available.
        """
        if self._sandbox:
            # Best-effort fallback: use monthly sandbox endpoint; caller will still store as yearly period.
            payload = {
                "datetime": datetime_iso,
                "latitude": latitude,
                "longitude": longitude,
            }
            out = await self._post("/horoscope/monthly", payload)
            return out.get("data", out) if isinstance(out, dict) else out
        payload = {
            "datetime": datetime_iso,
            "latitude": latitude,
            "longitude": longitude,
        }
        out = await self._post("/v2/astrology/prediction/yearly", payload)
        if isinstance(out, dict) and "data" in out:
            return out["data"]
        return out if isinstance(out, dict) else {}


def get_vedika_client() -> VedikaClient:
    """Factory for Vedika client."""
    return VedikaClient()
