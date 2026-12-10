"""Short-lived one-time codes used for email verification (screen 05).
Only the hash of the code is stored, never the plain value, so a
database leak doesn't hand out working codes.

Belongs to: Module 9 Login & Role-Based Access.
"""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy import Enum as SAEnum
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin
from app.modules.m09_auth_rbac.models.enums import EmailCodePurpose


class EmailCode(Base, TimestampMixin):
    __tablename__ = "email_codes"

    user_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    purpose: Mapped[EmailCodePurpose] = mapped_column(
        SAEnum(EmailCodePurpose, name="email_code_purpose", native_enum=True), nullable=False
    )
    code_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    def __repr__(self) -> str:  # pragma: no cover - debugging aid only
        return f"<EmailCode user_id={self.user_id} purpose={self.purpose.value}>"
