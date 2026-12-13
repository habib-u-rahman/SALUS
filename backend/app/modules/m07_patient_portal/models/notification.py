"""In-app notifications (dose due/missed, new warning, family invites) -
the frontend polls/reads these. Real phone push is future work; see the
Module 7 report's limitations section.

Belongs to: Module 7 Patient Portal.
"""

import uuid
from datetime import datetime
from enum import StrEnum

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy import Enum as SAEnum
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class NotificationKind(StrEnum):
    DOSE_DUE = "dose_due"
    DOSE_MISSED = "dose_missed"
    WARNING_NEW = "warning_new"
    FAMILY_INVITE = "family_invite"
    FAMILY_DOSE_DUE = "family_dose_due"


class Notification(Base, TimestampMixin):
    __tablename__ = "notifications"

    user_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    kind: Mapped[NotificationKind] = mapped_column(
        SAEnum(NotificationKind, name="notification_kind", native_enum=True), nullable=False
    )
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    body: Mapped[str] = mapped_column(String(400), nullable=False)
    data: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    user: Mapped["User"] = relationship()  # noqa: F821

    def __repr__(self) -> str:  # pragma: no cover - debugging aid only
        return f"<Notification {self.kind.value} user_id={self.user_id}>"
