"""Which nurse/doctor is assigned to which patient. Kept separate from the
patient record because an assignment links two other tables (User and
Patient) and changes independently of either one, e.g. when a shift
handover reassigns a nurse without touching the patient.

A row with unassigned_at = NULL is a current assignment.

Belongs to: Module 8 Doctor & Nurse Dashboard.
"""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, String
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class Assignment(Base, TimestampMixin):
    __tablename__ = "assignments"
    __table_args__ = (Index("ix_assignments_user_active", "user_id", "unassigned_at"),)

    patient_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    # "doctor" | "nurse"
    role_in_case: Mapped[str] = mapped_column(String(10), nullable=False)
    assigned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    unassigned_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
