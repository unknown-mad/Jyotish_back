from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, declarative_base

from .config import settings

SCHEMA_NAME = settings.DB_SCHEMA
USE_SCHEMA = settings.DATABASE_URL.startswith("postgresql")

engine = create_engine(
    settings.DATABASE_URL,
    echo=False,
    pool_pre_ping=True,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class BaseModel:
    __table_args__ = {"schema": SCHEMA_NAME} if USE_SCHEMA else {}


Base = declarative_base(cls=BaseModel)


def create_schema_and_tables():
    """Create PostgreSQL schema (if needed) and all tables."""
    if USE_SCHEMA:
        with engine.begin() as conn:
            conn.execute(text(f'CREATE SCHEMA IF NOT EXISTS "{SCHEMA_NAME}"'))
    Base.metadata.create_all(bind=engine)
    # Add columns if missing (existing DBs)
    if USE_SCHEMA:
        for table, col in [
            ("rashifals", "planetary_positions JSONB NULL"),
            ("compatibility_reports", "guna_milan_data JSONB NULL"),
            ("compatibility_reports", "nakshatra_porutham_data JSONB NULL"),
            ("compatibility_reports", "ashtakoot_match_data JSONB NULL"),
        ]:
            try:
                with engine.begin() as conn:
                    conn.execute(text(
                        f'ALTER TABLE "{SCHEMA_NAME}".{table} '
                        f'ADD COLUMN IF NOT EXISTS {col}'
                    ))
            except Exception:
                pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
