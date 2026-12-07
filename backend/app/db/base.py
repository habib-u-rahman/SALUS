"""Declarative SQLAlchemy Base that every model in the modules will inherit
from, plus a shared TimestampMixin for the id/created_at/updated_at columns
most tables need.

Belongs to: shared infrastructure (app/db), used by every module.
"""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


class TimestampMixin:
    """TODO: mix into real models once their tables are defined.

    Will add:
    - id: Mapped[int] primary key
    - created_at: Mapped[datetime] server default now()
    - updated_at: Mapped[datetime] server default now(), updated on change
    """
