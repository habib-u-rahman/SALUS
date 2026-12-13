"""Patients and beds.

Doctor/nurse-to-patient assignments live in their own file,
models/assignment.py. Ward lives in models/ward.py. This is the minimum
Module 8 needs for Module 1 (clinical intake) to have somewhere to attach
observations/allergies/generator runs to - the full patient record
(admissions history, assignments, discharge summaries, etc.) is Module 8's
own task.

Belongs to: Module 8 Doctor & Nurse Dashboard (minimal slice built early
for Module 1 Data Intake).
"""

import uuid
from datetime import date, datetime
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy import Enum as SAEnum
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.modules.m08_dashboard.models.ward import Ward
    from app.modules.m09_auth_rbac.models.user import User


class Bed(Base, TimestampMixin):
    __tablename__ = "beds"
    __table_args__ = (UniqueConstraint("ward_id", "label", name="uq_beds_ward_label"),)

    ward_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("wards.id"), nullable=False
    )
    label: Mapped[str] = mapped_column(String(40), nullable=False)
    is_icu: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_occupied: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    ward: Mapped["Ward"] = relationship()

    def __repr__(self) -> str:  # pragma: no cover - debugging aid only
        return f"<Bed {self.label!r}>"


class PatientSex(StrEnum):
    MALE = "male"
    FEMALE = "female"
    OTHER = "other"


class PatientStatus(StrEnum):
    ADMITTED = "admitted"
    DISCHARGED = "discharged"
    # A portal-only patient with no ward/bed - created the first time a
    # patient user opens the portal (see
    # m08_dashboard.services.patients.get_or_create_portal_patient) or
    # when a family member adds a dependent (Module 7).
    OUTPATIENT = "outpatient"


class Patient(Base, TimestampMixin):
    __tablename__ = "patients"

    mrn: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    date_of_birth: Mapped[date] = mapped_column(Date, nullable=False)
    sex: Mapped[PatientSex] = mapped_column(
        SAEnum(PatientSex, name="patient_sex", native_enum=True), nullable=False
    )
    weight_kg: Mapped[float | None] = mapped_column(Float)

    # Nullable: an outpatient (portal-only patient, or a Module 7
    # dependent) has no ward/bed at all.
    ward_id: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("wards.id")
    )
    # Unique (not just indexed): Postgres allows any number of NULL rows
    # under a unique constraint, so this reads as "at most one admitted
    # patient per bed" without needing a separate partial index.
    bed_id: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("beds.id"), unique=True
    )

    # For an admitted patient, when they were admitted; for an outpatient,
    # when this record was created - either way, "since when SALUS has
    # known about them".
    admitted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    admission_reason: Mapped[str | None] = mapped_column(Text)
    attending_doctor_id: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )

    status: Mapped[PatientStatus] = mapped_column(
        SAEnum(PatientStatus, name="patient_status", native_enum=True),
        nullable=False,
        default=PatientStatus.ADMITTED,
    )
    discharged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # One portal account per clinical patient record.
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), unique=True
    )
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    ward: Mapped["Ward | None"] = relationship(foreign_keys=[ward_id])
    bed: Mapped["Bed | None"] = relationship(foreign_keys=[bed_id])
    attending_doctor: Mapped["User | None"] = relationship(foreign_keys=[attending_doctor_id])
    user: Mapped["User | None"] = relationship(foreign_keys=[user_id])

    def __repr__(self) -> str:  # pragma: no cover - debugging aid only
        return f"<Patient {self.mrn} {self.full_name!r}>"
