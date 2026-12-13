"""Links a family member's SALUS account to a patient they look after
(Figma 16) - an elderly parent's own account, or a dependent child with
no account of their own.

Belongs to: Module 7 Patient Portal.
"""

import uuid
from datetime import datetime
from enum import StrEnum

from sqlalchemy import Boolean, DateTime, ForeignKey, String
from sqlalchemy import Enum as SAEnum
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class FamilyRelationship(StrEnum):
    FATHER = "father"
    MOTHER = "mother"
    SON = "son"
    DAUGHTER = "daughter"
    SPOUSE = "spouse"
    BROTHER = "brother"
    SISTER = "sister"
    GRANDPARENT = "grandparent"
    OTHER = "other"


class FamilyLinkStatus(StrEnum):
    INVITED = "invited"
    ACTIVE = "active"
    DECLINED = "declined"
    REMOVED = "removed"


class FamilyLink(Base, TimestampMixin):
    __tablename__ = "family_links"

    # The person looking after someone (always a real user account).
    owner_user_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    # The person looked after - their clinical Patient row (a dependent
    # has no user account at all; an adult family member's Patient row
    # is theirs, linked to their own user_id separately).
    patient_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("patients.id"), nullable=False
    )
    relationship_: Mapped[FamilyRelationship] = mapped_column(
        "relationship", SAEnum(FamilyRelationship, name="family_relationship", native_enum=True),
        nullable=False,
    )
    can_view_medicines: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    can_get_reminders: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    status: Mapped[FamilyLinkStatus] = mapped_column(
        SAEnum(FamilyLinkStatus, name="family_link_status", native_enum=True),
        nullable=False,
        default=FamilyLinkStatus.INVITED,
    )
    invited_contact: Mapped[str | None] = mapped_column(String(120))
    invite_token_hash: Mapped[str | None] = mapped_column(String(64))
    invited_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    removed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    removed_by: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )

    owner: Mapped["User"] = relationship(foreign_keys=[owner_user_id])  # noqa: F821
    patient: Mapped["Patient"] = relationship(foreign_keys=[patient_id])  # noqa: F821

    def __repr__(self) -> str:  # pragma: no cover - debugging aid only
        return f"<FamilyLink owner={self.owner_user_id} patient={self.patient_id} status={self.status.value}>"
