from sqlalchemy import or_

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import User
from ..utils.auth import create_access_token, decode_access_token, hash_password, verify_password
from ..services.otp_service import create_otp, verify_otp, send_otp

router = APIRouter()
security = HTTPBearer(auto_error=False)


def _normalize_identifier(email: str | None, mobile: str | None) -> str:
    """Normalize identifier for OTP storage/verify. Mobile: canonical 10-digit form for consistency."""
    val = (email or mobile or "").strip()
    if not val:
        return ""
    if "@" in val:
        return val.lower()
    # Mobile: digits only. For Indian numbers, normalize 919876543210 -> 9876543210
    digits = "".join(c for c in val if c.isdigit())
    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    return digits if digits else val


def _normalize_otp(otp: str | int | None) -> str:
    """Extract digits only (handles int, spaces, dashes)."""
    s = str(otp) if otp is not None else ""
    return "".join(c for c in s if c.isdigit())


class OtpSendRequest(BaseModel):
    mobile: str  # e.g. 9876543210 or +919876543210


class OtpVerifyRequest(BaseModel):
    mobile: str  # same format as send
    otp: str | int
    email: str | None = None
    name: str | None = None


class LoginRequest(BaseModel):
    mobile: str


class SignUpRequest(BaseModel):
    mobile: str
    name: str | None = None


@router.get("/check-mobile")
async def check_mobile(mobile: str, db: Session = Depends(get_db)):
    """Check if mobile exists. Returns { exists: true } for login, { exists: false } for signup redirect."""
    if not mobile or not mobile.strip():
        raise HTTPException(400, "mobile required")
    norm = _normalize_identifier(None, mobile)
    raw = mobile.strip()
    user = db.query(User).filter(or_(User.mobile == norm, User.mobile == raw)).first()
    return {"exists": user is not None}


@router.get("/check-email")
async def check_email(email: str, db: Session = Depends(get_db)):
    """Check if email exists."""
    if not email or not email.strip():
        raise HTTPException(400, "email required")
    user = db.query(User).filter(User.email == email.strip()).first()
    return {"exists": user is not None}


@router.post("/login")
async def login(payload: LoginRequest, db: Session = Depends(get_db)):
    """Send OTP to mobile. Then call /auth/otp/verify with mobile + otp."""
    identifier = _normalize_identifier(None, payload.mobile)
    if not identifier:
        raise HTTPException(400, "Invalid mobile number")
    code = create_otp(db, identifier, purpose="login")
    send_otp(identifier, code, "sms")
    return {"message": "OTP sent", "expires_in_minutes": 30}


@router.post("/signup")
async def signup(payload: SignUpRequest, db: Session = Depends(get_db)):
    """Send OTP to mobile. Then call /auth/otp/verify with mobile + otp + name."""
    identifier = _normalize_identifier(None, payload.mobile)
    if not identifier:
        raise HTTPException(400, "Invalid mobile number")
    code = create_otp(db, identifier, purpose="login")
    send_otp(identifier, code, "sms")
    return {"message": "OTP sent", "expires_in_minutes": 30}


@router.post("/otp/send")
async def otp_send(payload: OtpSendRequest, db: Session = Depends(get_db)):
    """Send OTP to mobile. Use same mobile format in /otp/verify."""
    identifier = _normalize_identifier(None, payload.mobile)
    if not identifier or len(identifier) < 10:
        raise HTTPException(400, "Invalid mobile number (min 10 digits)")
    code = create_otp(db, identifier, purpose="login")
    send_otp(identifier, code, "sms")
    return {"message": "OTP sent", "expires_in_minutes": 30, "mobile_normalized": identifier}


@router.post("/otp/verify")
async def otp_verify(payload: OtpVerifyRequest, db: Session = Depends(get_db)):
    """Verify OTP by mobile. Email optional - saved in user data only."""
    identifier = _normalize_identifier(None, payload.mobile)
    if not identifier:
        raise HTTPException(400, "Invalid mobile number")
    otp_clean = _normalize_otp(payload.otp)
    if len(otp_clean) != 6:
        raise HTTPException(400, "Invalid OTP. Please enter a 6-digit code.")
    if not verify_otp(db, identifier, otp_clean, purpose="login"):
        raise HTTPException(401, "Invalid or expired OTP. Please enter the correct code.")

    user = db.query(User).filter(User.mobile == identifier).first()
    if not user:
        user = User(
            mobile=identifier,
            email=(payload.email or "").strip() or None,
            name=payload.name,
        )
        db.add(user)
        db.commit()
        db.refresh(user)

    return {
        "token": create_access_token(user.id),
        "user": {
            "id": user.id,
            "email": user.email,
            "mobile": user.mobile,
            "name": user.name,
        },
    }


def get_current_user_id(
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
) -> int:
    """Require Bearer token and return user id. Use for protected routes."""
    if not credentials or not credentials.credentials:
        raise HTTPException(status_code=401, detail="Authorization header required")
    user_id = decode_access_token(credentials.credentials)
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return user_id


class ProfileUpdate(BaseModel):
    name: str | None = None
    email: str | None = None
    date_of_birth: str | None = None
    birth_time: str | None = None
    birth_place: str | None = None


@router.patch("/me")
async def update_me(
    payload: ProfileUpdate,
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Update current user profile (name, birth details)."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(404, "User not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        if v is not None:
            setattr(user, k, v)
    db.commit()
    db.refresh(user)
    return {
        "id": user.id,
        "email": user.email,
        "mobile": user.mobile,
        "name": user.name,
        "date_of_birth": user.date_of_birth,
        "birth_time": user.birth_time,
        "birth_place": user.birth_place,
    }


@router.get("/me")
async def get_me(
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Get current user (requires Bearer token)."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return {
        "id": user.id,
        "email": user.email,
        "mobile": user.mobile,
        "name": user.name,
        "date_of_birth": user.date_of_birth,
        "birth_time": user.birth_time,
        "birth_place": user.birth_place,
    }
