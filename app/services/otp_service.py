import random
from datetime import datetime, timedelta, timezone

from sqlalchemy import or_, func
from sqlalchemy.orm import Session

from ..models import OTP
from ..config import settings

OTP_EXPIRE_MINUTES = 30
OTP_LENGTH = 6


def generate_otp() -> str:
    """Generate 6-digit OTP (no leading zero - avoids int/string issues)."""
    n = random.randint(10 ** (OTP_LENGTH - 1), 10**OTP_LENGTH - 1)
    return str(n)


def _now():
    return datetime.now(timezone.utc)


def create_otp(db: Session, identifier: str, purpose: str = "login") -> str:
    """Create OTP - save all OTPs in table, no override based on status (verified/unverified)."""
    code = generate_otp()
    otp = OTP(
        identifier=identifier,
        otp_code=code,
        purpose=purpose,
        expires_at=_now() + timedelta(minutes=OTP_EXPIRE_MINUTES),
    )
    db.add(otp)
    db.commit()
    return code


def verify_otp(db: Session, identifier: str, code: str, purpose: str = "login") -> bool:
    """Verify OTP - match identifier + code. In dev mode, skip expiry/verified checks."""
    identifier = (identifier or "").strip()
    if not identifier:
        return False
    code_clean = "".join(c for c in str(code) if c.isdigit()) if code is not None else ""
    if len(code_clean) != 6:
        return False
    # Base filter: identifier + code + purpose
    is_email = "@" in identifier
    if is_email:
        id_match = func.lower(OTP.identifier) == identifier.lower()
    else:
        id_match = OTP.identifier == identifier
    q = db.query(OTP).filter(id_match, OTP.otp_code == code_clean, OTP.purpose == purpose)
    if not getattr(settings, "OTP_DEV_MODE", False):
        q = q.filter(
            or_(OTP.verified.is_(False), OTP.verified.is_(None)),
            OTP.expires_at > func.now(),
        )
    otp = q.order_by(OTP.created_at.desc()).first()
    if not otp:
        return False
    otp.verified = True
    db.commit()
    return True


def send_otp(identifier: str, code: str, channel: str) -> None:
    """Send OTP via SMS or email. Integrate Twilio/MSG91/SendGrid for production."""
    if settings.OTP_DEV_MODE:
        print(f"[OTP DEV] {channel} {identifier}: {code}")
    # TODO: integrate SMS (MSG91, Twilio) / Email (SendGrid, AWS SES)
