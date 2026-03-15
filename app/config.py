from pathlib import Path
from typing import Optional

from pydantic import model_validator
from pydantic_settings import BaseSettings

# Ensure .env is loaded from jyotish_api directory
_ENV_PATH = Path(__file__).resolve().parent.parent / ".env"


class Settings(BaseSettings):
    DATABASE_URL: Optional[str] = None
    DB_USER: str = "postgres"
    DB_PASSWORD: str = ""
    DB_HOST: str = "localhost"
    DB_PORT: str = "5432"
    DB_NAME: str = "postgres"
    DB_SCHEMA: str = "Jyotish_Uat"  # Auto-created on startup; used in all models
    API_PREFIX: str = "/api"
    VEDIKA_API_KEY: Optional[str] = None
    VEDIKA_USE_SANDBOX: bool = True  # True=UAT (mock data, no key) | False=Production (real data, API key required)
    VEDIKA_BASE_URL: Optional[str] = None  # Optional override; else derived from VEDIKA_USE_SANDBOX
    JWT_SECRET_KEY: str = "change-me-in-production"
    OTP_DEV_MODE: bool = True  # log OTP to console; set False when SMS/email provider is configured
    HOROSCOPE_API_URL: Optional[str] = None  # optional external horoscope API base URL for daily rashifal
    FCM_SERVER_KEY: Optional[str] = None  # Firebase Cloud Messaging server key for push notifications
    
    model_config = {
        "env_file": str(_ENV_PATH) if _ENV_PATH.exists() else ".env",
        "env_file_encoding": "utf-8",
    }

    @model_validator(mode="after")
    def set_database_url(self) -> "Settings":
        if not self.DATABASE_URL:
            pwd = self.DB_PASSWORD or "postgres"
            self.DATABASE_URL = f"postgresql://{self.DB_USER}:{pwd}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
        return self

    @model_validator(mode="after")
    def set_vedika_base_url(self) -> "Settings":
        """Set Vedika base URL from VEDIKA_USE_SANDBOX if VEDIKA_BASE_URL not set."""
        if not self.VEDIKA_BASE_URL:
            self.VEDIKA_BASE_URL = (
                "https://api.vedika.io/sandbox"
                if self.VEDIKA_USE_SANDBOX
                else "https://api.vedika.io"
            )
        return self


settings = Settings()
