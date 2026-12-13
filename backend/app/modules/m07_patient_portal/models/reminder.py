"""Dose reminders and the doses they (or a manual "I took it") generate.

Design choice: the old scaffold had three tables (Reminder, ReminderLog,
DoseLog) for what is really one idea - "a dose that is due, and what
happened to it". This file keeps Reminder (the recurring schedule) and
replaces both ReminderLog and dose_log.DoseLog with one ScheduledDose
table: reminder_id is nullable, so a PRN/no-reminder dose the patient
logs manually (Figma 14's "when needed" medicines) is simply a
ScheduledDose with reminder_id=None, due_at=taken_at, status=taken -
one history table instead of two mostly-identical ones.

Belongs to: Module 7 Patient Portal.
"""

import uuid
from datetime import datetime
from enum import StrEnum

from sqlalchemy import Boolean, DateTime, ForeignKey, String, UniqueConstraint
from sqlalchemy import Enum as SAEnum
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class Reminder(Base, TimestampMixin):
    __tablename__ = "reminders"

    medication_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("medications.id"), nullable=False
    )
    # ["08:30", "20:30"] - kept as JSON text rather than a Postgres TIME[]
    # array so the API can read/write it with no extra (de)serialisation.
    times: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    # 0=Monday ... 6=Sunday; defaults to every day.
    days_of_week: Mapped[list] = mapped_column(
        JSONB, default=lambda: list(range(7)), nullable=False
    )
    timing_note: Mapped[str | None] = mapped_column(String(80))
    active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_by: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )

    medication: Mapped["Medication"] = relationship()  # noqa: F821

    def __repr__(self) -> str:  # pragma: no cover - debugging aid only
        return f"<Reminder medication_id={self.medication_id} times={self.times}>"


class DoseStatus(StrEnum):
    DUE = "due"
    TAKEN = "taken"
    MISSED = "missed"
    SKIPPED = "skipped"


class ScheduledDose(Base, TimestampMixin):
    __tablename__ = "scheduled_doses"
    __table_args__ = (UniqueConstraint("reminder_id", "due_at", name="uq_scheduled_dose_reminder_time"),)

    # Null for a dose logged with no reminder behind it (PRN, or a
    # one-off manual entry) - Postgres allows any number of NULLs under a
    # unique constraint, so this doesn't block multiple such logs.
    reminder_id: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("reminders.id")
    )
    medication_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("medications.id"), nullable=False
    )
    patient_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("patients.id"), nullable=False
    )
    due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[DoseStatus] = mapped_column(
        SAEnum(DoseStatus, name="dose_status", native_enum=True), nullable=False, default=DoseStatus.DUE
    )
    responded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    logged_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )

    reminder: Mapped["Reminder | None"] = relationship()
    medication: Mapped["Medication"] = relationship()  # noqa: F821
    patient: Mapped["Patient"] = relationship()  # noqa: F821

    def __repr__(self) -> str:  # pragma: no cover - debugging aid only
        return f"<ScheduledDose due_at={self.due_at} status={self.status.value}>"
