"""A patient's combined medicine list and the safety warnings checked
against it - the minimum Module 4 RiskBridge slice Module 7's patient
portal needs to exist. Module 4 itself (Zehra) extends this: recomputing
current_safety from kidney/liver clearance as a patient's condition
changes, a safety-rating history table, and swapping the interaction
provider from LocalInteractionProvider to a real DDInter-backed one
(services/interactions.py already defines the interface that plugs into).

Belongs to: Module 4 RiskBridge (minimum slice for Module 7 Patient Portal).
"""

import uuid
from datetime import date, datetime
from enum import StrEnum

from sqlalchemy import Date, DateTime, ForeignKey, String, Text
from sqlalchemy import Enum as SAEnum
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class MedicationForm(StrEnum):
    TABLET = "tablet"
    CAPSULE = "capsule"
    SYRUP = "syrup"
    INJECTION = "injection"
    INHALER = "inhaler"
    DROPS = "drops"
    CREAM = "cream"
    OTHER = "other"


class MedicationFrequency(StrEnum):
    ONCE_DAILY = "once_daily"
    TWICE_DAILY = "twice_daily"
    THREE_TIMES_DAILY = "three_times_daily"
    FOUR_TIMES_DAILY = "four_times_daily"
    EVERY_X_HOURS = "every_x_hours"
    WEEKLY = "weekly"
    WHEN_NEEDED = "when_needed"


class MedicationTiming(StrEnum):
    ANY = "any"
    BEFORE_MEAL = "before_meal"
    WITH_MEAL = "with_meal"
    AFTER_MEAL = "after_meal"
    BEDTIME = "bedtime"


class PrescriberType(StrEnum):
    SALUS_DOCTOR = "salus_doctor"
    EXTERNAL = "external"
    SELF = "self"


class MedicationStatus(StrEnum):
    ACTIVE = "active"
    STOPPED = "stopped"


class MedicationSource(StrEnum):
    MANUAL = "manual"
    PHOTO_BOX = "photo_box"
    PHOTO_PRESCRIPTION = "photo_prescription"
    HOSPITAL = "hospital"


class MedicationSafety(StrEnum):
    SAFE = "safe"
    CHECK = "check"
    UNSAFE = "unsafe"
    UNKNOWN = "unknown"


class Medication(Base, TimestampMixin):
    __tablename__ = "medications"

    patient_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("patients.id"), nullable=False
    )
    brand_name: Mapped[str] = mapped_column(String(120), nullable=False)
    generic_name: Mapped[str] = mapped_column(String(120), nullable=False)
    rxcui: Mapped[str | None] = mapped_column(String(20))
    strength: Mapped[str | None] = mapped_column(String(40))
    form: Mapped[MedicationForm] = mapped_column(
        SAEnum(MedicationForm, name="medication_form", native_enum=True), nullable=False
    )
    dose_text: Mapped[str] = mapped_column(String(80), nullable=False)
    frequency: Mapped[MedicationFrequency] = mapped_column(
        SAEnum(MedicationFrequency, name="medication_frequency", native_enum=True), nullable=False
    )
    frequency_note: Mapped[str | None] = mapped_column(String(160))
    timing: Mapped[MedicationTiming] = mapped_column(
        SAEnum(MedicationTiming, name="medication_timing", native_enum=True),
        nullable=False,
        default=MedicationTiming.ANY,
    )

    prescriber_type: Mapped[PrescriberType] = mapped_column(
        SAEnum(PrescriberType, name="prescriber_type", native_enum=True), nullable=False
    )
    prescriber_user_id: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    prescriber_name: Mapped[str | None] = mapped_column(String(120))
    prescriber_clinic: Mapped[str | None] = mapped_column(String(120))

    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date | None] = mapped_column(Date)
    status: Mapped[MedicationStatus] = mapped_column(
        SAEnum(MedicationStatus, name="medication_status", native_enum=True),
        nullable=False,
        default=MedicationStatus.ACTIVE,
    )
    stopped_reason: Mapped[str | None] = mapped_column(Text)

    source: Mapped[MedicationSource] = mapped_column(
        SAEnum(MedicationSource, name="medication_source", native_enum=True),
        nullable=False,
        default=MedicationSource.MANUAL,
    )
    scan_id: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("medicine_scans.id")
    )
    added_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    notes: Mapped[str | None] = mapped_column(Text)

    current_safety: Mapped[MedicationSafety] = mapped_column(
        SAEnum(MedicationSafety, name="medication_safety", native_enum=True),
        nullable=False,
        default=MedicationSafety.UNKNOWN,
    )

    patient: Mapped["Patient"] = relationship(foreign_keys=[patient_id])  # noqa: F821

    def __repr__(self) -> str:  # pragma: no cover - debugging aid only
        return f"<Medication {self.brand_name!r} status={self.status.value}>"


class WarningKind(StrEnum):
    INTERACTION = "interaction"
    DUPLICATE_INGREDIENT = "duplicate_ingredient"
    ALLERGY = "allergy"


class WarningSeverity(StrEnum):
    MINOR = "minor"
    MODERATE = "moderate"
    MAJOR = "major"


class WarningStatus(StrEnum):
    OPEN = "open"
    ACKNOWLEDGED = "acknowledged"
    RESOLVED = "resolved"


class MedicationWarning(Base, TimestampMixin):
    __tablename__ = "medication_warnings"

    patient_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("patients.id"), nullable=False
    )
    # medication_b_id is null for a single-drug warning (e.g. an allergy
    # match); for a pair warning, a_id/b_id are always stored with a < b
    # (by id) so the same pair is never recorded as two separate rows.
    medication_a_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("medications.id"), nullable=False
    )
    medication_b_id: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("medications.id")
    )
    kind: Mapped[WarningKind] = mapped_column(
        SAEnum(WarningKind, name="warning_kind", native_enum=True), nullable=False
    )
    severity: Mapped[WarningSeverity] = mapped_column(
        SAEnum(WarningSeverity, name="warning_severity", native_enum=True), nullable=False
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    what_it_means: Mapped[str] = mapped_column(Text, nullable=False)
    what_you_can_do: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    get_help_if: Mapped[str | None] = mapped_column(Text)
    sources: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)

    status: Mapped[WarningStatus] = mapped_column(
        SAEnum(WarningStatus, name="warning_status", native_enum=True),
        nullable=False,
        default=WarningStatus.OPEN,
    )
    acknowledged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    checked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    patient: Mapped["Patient"] = relationship(foreign_keys=[patient_id])  # noqa: F821
    medication_a: Mapped["Medication"] = relationship(foreign_keys=[medication_a_id])
    medication_b: Mapped["Medication | None"] = relationship(foreign_keys=[medication_b_id])

    def __repr__(self) -> str:  # pragma: no cover - debugging aid only
        return f"<MedicationWarning {self.kind.value} status={self.status.value}>"
