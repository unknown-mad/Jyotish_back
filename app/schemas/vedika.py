from pydantic import BaseModel
from typing import Optional


class BirthDetailsVedika(BaseModel):
    """Birth details for Vedika API (datetime + lat/lng + timezone)."""

    datetime: str  # ISO format: "1990-01-15T14:30:00"
    latitude: float
    longitude: float
    timezone: str = "+05:30"


class PersonVedika(BaseModel):
    """Person birth details for compatibility."""

    date_of_birth: str
    time_of_birth: str
    place_of_birth: str


class ChartRequest(BaseModel):
    date_of_birth: str
    time_of_birth: str
    place_of_birth: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    timezone: Optional[str] = "+05:30"
    chart_type: Optional[str] = "D1"


class CompatibilityRequest(BaseModel):
    person1: PersonVedika
    person2: PersonVedika


class MatchingRequest(CompatibilityRequest):
    """Compatibility + optional kundli ids to save report."""
    male_kundli_id: Optional[int] = None
    female_kundli_id: Optional[int] = None


class AstrologyQueryRequest(BaseModel):
    question: str
    birth_details: BirthDetailsVedika
    language: Optional[str] = "en"


class AstrologyQueryByPlaceRequest(BaseModel):
    """AI query using place_of_birth (mobile-friendly). Backend uses approximate coords."""
    question: str
    date_of_birth: str  # DD-MM-YYYY or YYYY-MM-DD
    time_of_birth: str = "00:00:00"
    place_of_birth: str
    timezone: Optional[str] = "+05:30"
    language: Optional[str] = "en"


class MuhurtaRequest(BaseModel):
    """Request for auspicious muhurta timings."""
    activity: str = "marriage"  # marriage, engagement, travel, etc.
    start_date: str  # YYYY-MM-DD
    end_date: str  # YYYY-MM-DD (max 90 days range)
    place_of_birth: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    timezone: Optional[str] = "Asia/Kolkata"
    birth_nakshatra: Optional[str] = None
    max_results: Optional[int] = 10


class PanchangRequest(BaseModel):
    """Request for panchang (tithi, nakshatra, yoga, karana)."""
    date: Optional[str] = None  # YYYY-MM-DD, default today
    time: Optional[str] = "12:00:00"  # HH:MM:SS for the date
    place_of_birth: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    timezone: Optional[str] = "+05:30"


class ChartWithAIRequest(BaseModel):
    """Birth chart + AI astrology query in one request."""
    date_of_birth: str
    time_of_birth: str
    place_of_birth: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    timezone: Optional[str] = "+05:30"
    question: str
    language: Optional[str] = "en"
