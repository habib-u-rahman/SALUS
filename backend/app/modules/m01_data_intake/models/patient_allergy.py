"""A patient's known drug/substance allergies.

Design choice: allergies get their own model here in m01_data_intake
rather than extra columns on m08_dashboard.Patient. Allergies arrive the
same way vitals/labs/prescriptions do - as a discrete, timestamped FHIR
AllergyIntolerance resource via intake, not as part of the patient's
demographic record - and m04_riskbridge's interaction checking and
m05_agents_workflow's Interaction Checker agent both need the full
allergy history (including resolved/inactive entries), not just a
"current allergies" field on Patient. Keeping it here also matches how
Observation (this module) already represents everything that comes in
as a FHIR resource over time, instead of mutating Patient in place.

Belongs to: Module 1 Data Intake.
"""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy import Enum as SAEnum
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin
from app.modules.m01_data_intake.models.enums import AllergySeverity, AllergyStatus


class PatientAllergy(Base, TimestampMixin):
    __tablename__ = "patient_allergies"

    patient_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("patients.id"), nullable=False
    )
    substance: Mapped[str] = mapped_column(String(120), nullable=False)
    rxcui: Mapped[str | None] = mapped_column(String(20))
    reaction: Mapped[str | None] = mapped_column(String(200))
    severity: Mapped[AllergySeverity | None] = mapped_column(
        SAEnum(AllergySeverity, name="allergy_severity", native_enum=True)
    )
    status: Mapped[AllergyStatus] = mapped_column(
        SAEnum(AllergyStatus, name="allergy_status", native_enum=True),
        nullable=False,
        default=AllergyStatus.ACTIVE,
    )
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    recorded_by: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    fhir_json: Mapped[dict | None] = mapped_column(JSONB)

    patient: Mapped["Patient"] = relationship(foreign_keys=[patient_id])  # noqa: F821
    recorded_by_user: Mapped["User | None"] = relationship(foreign_keys=[recorded_by])  # noqa: F821

    def __repr__(self) -> str:  # pragma: no cover - debugging aid only
        return f"<PatientAllergy {self.substance!r} status={self.status.value}>"
