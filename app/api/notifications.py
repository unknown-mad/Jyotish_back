"""Push notifications: register device tokens, send from dashboard."""

import httpx
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from ..config import settings
from ..database import get_db
from ..models import DeviceToken, NotificationLog, User
from ..utils.auth import decode_access_token
from .auth import get_current_user_id

router = APIRouter()
security = HTTPBearer(auto_error=False)


class RegisterTokenRequest(BaseModel):
    token: str
    platform: str = "android"  # android, ios


class SendNotificationRequest(BaseModel):
    title: str
    body: str = ""
    target: str = "all"  # all = all registered devices


def _fcm_send(tokens: list[str], title: str, body: str) -> int:
    """Send via FCM legacy HTTP API. Returns count of successful sends."""
    key = (settings.FCM_SERVER_KEY or "").strip()
    if not key or not tokens:
        return 0
    sent = 0
    for t in tokens:
        if not t or len(t) < 10:
            continue
        try:
            with httpx.Client(timeout=10.0) as client:
                r = client.post(
                    "https://fcm.googleapis.com/fcm/send",
                    headers={
                        "Content-Type": "application/json",
                        "Authorization": f"key={key}",
                    },
                    json={
                        "to": t,
                        "notification": {"title": title, "body": body},
                        "data": {"title": title, "body": body},
                    },
                )
                if r.status_code == 200:
                    sent += 1
        except Exception:
            pass
    return sent


def _get_optional_user_id(credentials: HTTPAuthorizationCredentials | None = Depends(security)):
    if not credentials or not credentials.credentials:
        return None
    try:
        return decode_access_token(credentials.credentials)
    except Exception:
        return None


@router.post("/register")
async def register_token(
    payload: RegisterTokenRequest,
    user_id: int | None = Depends(_get_optional_user_id),
    db: Session = Depends(get_db),
):
    """Register FCM device token. Optional auth: if Bearer token sent, link to user."""
    token = (payload.token or "").strip()
    if not token or len(token) < 10:
        raise HTTPException(400, "Valid token required")
    platform = (payload.platform or "android").lower()[:20]
    mobile = None
    if user_id:
        user = db.query(User).filter(User.id == user_id).first()
        if user:
            mobile = user.mobile
    existing = db.query(DeviceToken).filter(DeviceToken.token == token).first()
    if existing:
        existing.user_id = user_id
        existing.mobile = mobile
        existing.platform = platform
        db.commit()
        db.refresh(existing)
        return {"ok": True, "message": "Token updated"}
    dt = DeviceToken(token=token, user_id=user_id, mobile=mobile, platform=platform)
    db.add(dt)
    db.commit()
    db.refresh(dt)
    return {"ok": True, "message": "Token registered"}


@router.post("/send")
async def send_notification(
    payload: SendNotificationRequest,
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Send push notification to all registered devices. Requires auth (dashboard)."""
    title = (payload.title or "").strip()
    if not title:
        raise HTTPException(400, "Title required")
    body = (payload.body or "").strip()
    target = (payload.target or "all").strip().lower()

    rows = db.query(DeviceToken).filter(DeviceToken.token != None).all()
    tokens = [r.token for r in rows if r.token]
    sent = _fcm_send(tokens, title, body) if tokens else 0

    log = NotificationLog(
        title=title,
        body=body,
        target=target,
        recipient_count=len(tokens),
    )
    db.add(log)
    db.commit()

    return {
        "ok": True,
        "sent": sent,
        "total_tokens": len(tokens),
        "message": f"Notification sent to {sent} device(s)" if settings.FCM_SERVER_KEY else "FCM_SERVER_KEY not set; no devices notified",
    }


@router.get("/tokens")
async def list_tokens(
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """List registered device tokens (for dashboard)."""
    rows = db.query(DeviceToken).order_by(DeviceToken.created_at.desc()).limit(500).all()
    return [
        {
            "id": r.id,
            "platform": r.platform,
            "user_id": r.user_id,
            "mobile": r.mobile,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
    for r in rows
    ]


@router.get("/log")
async def list_notification_log(
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """List sent notifications (for dashboard)."""
    rows = db.query(NotificationLog).order_by(NotificationLog.created_at.desc()).limit(100).all()
    return [
        {
            "id": r.id,
            "title": r.title,
            "body": r.body,
            "target": r.target,
            "recipient_count": r.recipient_count,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
    for r in rows
    ]
