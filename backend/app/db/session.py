"""SQLAlchemy engine creation and the get_db dependency used by API routes
to obtain a database session.

Belongs to: shared infrastructure (app/db), used by every module.
"""

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings

engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True)

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def get_db() -> Generator[Session]:
    """FastAPI dependency: yields a session, closing it after the request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
