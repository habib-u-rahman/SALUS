"""Doctor (PMDC) / nurse (Staff ID) licence details, ward assignment, and
the automatic-checks snapshot the admin "Account requests" screen (Figma
32/33) reads from - staff accounts stay pending_approval/needs_info on
the User row until an administrator approves them.

Belongs to: Module 9 Login & Role-Based Access.
"""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy import Enum as SAEnum
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin
from app.modules.m09_auth_rbac.models.enums import LicenceType


class StaffProfile(Base, TimestampMixin):
    __tablename__ = "staff_profiles"

    user_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    licence_type: Mapped[LicenceType] = mapped_column(
        SAEnum(LicenceType, name="licence_type", native_enum=True), nullable=False
    )
    licence_number: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)
    ward_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("wards.id"), nullable=False
    )

    checks: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)

    reviewed_by: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    review_note: Mapped[str | None] = mapped_column(Text)
    rejection_reason: Mapped[str | None] = mapped_column(Text)
    info_request_message: Mapped[str | None] = mapped_column(Text)

    user: Mapped["User"] = relationship(  # noqa: F821
        back_populates="staff_profile", foreign_keys=[user_id]
    )
    ward: Mapped["Ward"] = relationship()  # noqa: F821

    def __repr__(self) -> str:  # pragma: no cover - debugging aid only
        return f"<StaffProfile {self.licence_type.value}:{self.licence_number!r}>"
