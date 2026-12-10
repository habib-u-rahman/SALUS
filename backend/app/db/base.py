"""Declarative SQLAlchemy Base that every model in the modules will inherit
from, plus a shared TimestampMixin for the id/created_at/updated_at columns
most tables need.

Belongs to: shared infrastructure (app/db), used by every module.
"""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, func
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class TimestampMixin:
    """Mix into real models: a UUID primary key plus created_at/updated_at.

    UUID (not a serial int) so ids can be generated client-side before an
    insert and never leak a guessable sequence (e.g. user_id in a URL).
    """

    id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
