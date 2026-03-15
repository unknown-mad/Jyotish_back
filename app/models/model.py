"""SQLAlchemy models for Jyotish API."""
from sqlalchemy import Boolean, Column, DateTime, Float, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.sql import func

from ..database import Base

class User(Base):
    """Dashboard user - profile & birth details."""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=True)
    email = Column(String(255), unique=True, index=True, nullable=True)
    mobile = Column(String(20), unique=True, index=True, nullable=True)
    password_hash = Column(String(255), nullable=True)
    date_of_birth = Column(String(20), nullable=True)
    birth_time = Column(String(20), nullable=True)
    birth_place = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())


class OTP(Base):
    """OTP for verification - login, signup, password reset."""
    __tablename__ = "otps"

    id = Column(Integer, primary_key=True, index=True)
    identifier = Column(String(255), index=True, nullable=False)
    otp_code = Column(String(10), nullable=False)
    purpose = Column(String(50), default="login")
    verified = Column(Boolean, default=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class ApiLog(Base):
    """Log of external API calls (Vedika, etc.)."""
    __tablename__ = "api_logs"

    id = Column(Integer, primary_key=True, index=True)
    api_type = Column(String(50), nullable=False)
    request_data = Column(JSONB, nullable=True)
    response_data = Column(JSONB, nullable=True)
    user_id = Column(Integer, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class Kundali(Base):
    """Birth chart record."""
    __tablename__ = "kundalis"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=True)
    name = Column(String(255), nullable=False)
    date_of_birth = Column(String(20), nullable=False)
    time_of_birth = Column(String(20), nullable=False)
    place_of_birth = Column(String(255), nullable=False)
    lagna_chart = Column(JSONB, nullable=True)
    navamsa_chart = Column(JSONB, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class Planet(Base):
    """Planet position in a Kundali."""
    __tablename__ = "planets"

    id = Column(Integer, primary_key=True, index=True)
    kundali_id = Column(Integer, nullable=False)
    name = Column(String(50), nullable=False)
    sign = Column(String(50), nullable=True)
    house = Column(Integer, nullable=True)
    degrees = Column(Float, nullable=True)


class CompatibilityReport(Base):
    """Kundali matching report (legacy + extended)."""
    __tablename__ = "compatibility_reports"

    id = Column(Integer, primary_key=True, index=True)
    male_kundli_id = Column(Integer, nullable=True)
    female_kundli_id = Column(Integer, nullable=True)
    guna_score = Column(Float, nullable=True)
    report_text = Column(Text, nullable=True)
    guna_milan_data = Column(JSONB, nullable=True)  # v2/astrology/guna-milan response
    nakshatra_porutham_data = Column(JSONB, nullable=True)  # v2/astrology/nakshatra-porutham response
    ashtakoot_match_data = Column(JSONB, nullable=True)  # v2/astrology/ashtakoot-match response
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class KundaliMatchingResult(Base):
    """Full Kundali matching result: Guna Milan, Nakshatra Porutham, Ashtakoot Match (production)."""
    __tablename__ = "kundali_matching_results"

    id = Column(Integer, primary_key=True, index=True)
    male_kundli_id = Column(Integer, nullable=True, index=True)
    female_kundli_id = Column(Integer, nullable=True, index=True)
    guna_milan_data = Column(JSONB, nullable=True)
    nakshatra_porutham_data = Column(JSONB, nullable=True)
    ashtakoot_match_data = Column(JSONB, nullable=True)
    combined_data = Column(JSONB, nullable=True)  # merged payload for API response
    guna_score = Column(Float, nullable=True)
    source = Column(String(50), default="vedika")  # vedika_sandbox, vedika_production
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class Wallet(Base):
    """User wallet balance."""
    __tablename__ = "wallets"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False)
    balance = Column(Float, default=0.0)
    used_coupons = Column(JSONB, nullable=True)  # list of coupon codes
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())


class WalletTransaction(Base):
    """Wallet credit/debit transaction."""
    __tablename__ = "wallet_transactions"

    id = Column(Integer, primary_key=True, index=True)
    wallet_id = Column(Integer, nullable=False)
    amount = Column(Float, nullable=False)
    type = Column(String(20), nullable=False)  # credit, debit
    coupon_code = Column(String(50), nullable=True)
    cashback = Column(Float, default=0.0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class Rashifal(Base):
    """Daily/weekly/monthly horoscope (rashifal) by zodiac sign, stored per date."""
    __tablename__ = "rashifals"

    id = Column(Integer, primary_key=True, index=True)
    date = Column(String(10), nullable=False, index=True)  # YYYY-MM-DD
    zodiac_sign = Column(String(50), nullable=False, index=True)
    period = Column(String(20), default="daily")  # daily, weekly, monthly
    prediction = Column(Text, nullable=True)  # summary or general text
    prediction_details = Column(JSONB, nullable=True)  # { general, love, career, health, finance, lucky_number, lucky_color, lucky_time }
    planetary_positions = Column(JSONB, nullable=True)  # { sun, moon, mars } with sign, degree
    source = Column(String(100), nullable=True)  # e.g. vedika, external, seed
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())


class Panchang(Base):
    """Panchang (Vedic calendar) per date, saved from Vedika API."""
    __tablename__ = "panchangs"

    id = Column(Integer, primary_key=True, index=True)
    date = Column(String(10), nullable=False, unique=True, index=True)  # YYYY-MM-DD
    location = Column(String(255), nullable=True)
    data = Column(JSONB, nullable=True)  # full Vedika response: tithi, nakshatra, yoga, karana, vara, sunrise, sunset, etc.
    source = Column(String(100), default="vedika")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())


class Coupon(Base):
    """Promo/cashback coupon."""
    __tablename__ = "coupons"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(50), unique=True, nullable=False)
    coupon_type = Column(String(20), nullable=False)  # percent, flat
    value = Column(Float, nullable=False)
    min_amount = Column(Float, default=0.0)
    description = Column(String(255), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class DeviceToken(Base):
    """FCM/APNs device token for push notifications."""
    __tablename__ = "device_tokens"

    id = Column(Integer, primary_key=True, index=True)
    token = Column(String(512), nullable=False, index=True)
    user_id = Column(Integer, nullable=True, index=True)
    mobile = Column(String(20), nullable=True, index=True)
    platform = Column(String(20), default="android")  # android, ios
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())


class NotificationLog(Base):
    """Log of sent push notifications (for dashboard / in-app list)."""
    __tablename__ = "notification_logs"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    body = Column(Text, nullable=True)
    target = Column(String(50), default="all")  # all, user_id, mobile
    recipient_count = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
