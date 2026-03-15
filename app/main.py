from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .database import Base, create_schema_and_tables
from .models import User, OTP, Rashifal, Panchang, DeviceToken, NotificationLog  # noqa: F401
from .api import users, auth, payment, rashifal, kundali, matching, vedika, wallet, coupon, notifications


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_schema_and_tables()
    sandbox = getattr(settings, "VEDIKA_USE_SANDBOX", None)
    base = getattr(settings, "VEDIKA_BASE_URL", "?")
    print(f"[Jyotish API] Vedika: VEDIKA_BASE_URL={base} | VEDIKA_USE_SANDBOX={sandbox}")
    yield
    # shutdown


app = FastAPI(
    title="Jyotish API",
    version="1.0.0",
    description="Backend API for Astro Jyotish app - FastAPI + PostgreSQL",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve routes with no prefix so /rashifal/today works (app calls base + /rashifal/today)
app.include_router(auth.router, prefix="/auth", tags=["auth"])
app.include_router(users.router, prefix="/users", tags=["users"])
app.include_router(payment.router, prefix="/payment", tags=["payment"])
app.include_router(rashifal.router, prefix="/rashifal", tags=["rashifal"])
app.include_router(kundali.router, prefix="/kundali", tags=["kundali"])
app.include_router(matching.router, prefix="/matching", tags=["matching"])
app.include_router(vedika.router, prefix="/vedika", tags=["vedika"])
app.include_router(wallet.router, prefix="/wallet", tags=["wallet"])
app.include_router(coupon.router, prefix="/coupon", tags=["coupon"])
app.include_router(notifications.router, prefix="/notifications", tags=["notifications"])
# Also serve under /api so /api/rashifal/today works (proxies or overrides that use /api)
_api = (getattr(settings, "API_PREFIX", "") or "").strip().rstrip("/")
if _api:
    app.include_router(rashifal.router, prefix=f"{_api}/rashifal", tags=["rashifal-api"])


@app.get("/health")
async def health():
    return {"status": "ok"}
