"""Time-ordered vital signs, lab results and assessments recorded for a
patient - the permanent, never-deleted history every other module reads
(Module 2 training/inference, Module 8 timeline, Module 4 RiskBridge).

A "panel" is one nurse Save (Figma 20) or one FHIR Bundle: every
Observation row created together shares the same panel_id, so the API can
return/replay "what was saved in that one action" as a group.

Belongs to: Module 1 Data Intake.
"""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Index, String, Text, UniqueConstraint
from sqlalchemy import Enum as SAEnum
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin
from app.modules.m01_data_intake.models.enums import (
    ObservationCategory,
    ObservationSource,
    ObservationStatus,
)


class Observation(Base, TimestampMixin):
    __tablename__ = "observations"
    __table_args__ = (
        Index("ix_observations_patient_name_effective", "patient_id", "name", "effective_at"),
        Index("ix_observations_patient_effective", "patient_id", "effective_at"),
        UniqueConstraint(
            "patient_id", "code", "effective_at", "source", name="uq_observations_dedupe"
        ),
    )

    patient_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("patients.id"), nullable=False
    )
    category: Mapped[ObservationCategory] = mapped_column(
        SAEnum(ObservationCategory, name="observation_category", native_enum=True), nullable=False
    )
    code: Mapped[str] = mapped_column(String(20), nullable=False)
    name: Mapped[str] = mapped_column(String(60), nullable=False)

    value_num: Mapped[float | None] = mapped_column(Float)
    value_text: Mapped[str | None] = mapped_column(String(60))
    unit: Mapped[str | None] = mapped_column(String(30))

    effective_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    source: Mapped[ObservationSource] = mapped_column(
        SAEnum(ObservationSource, name="observation_source", native_enum=True), nullable=False
    )
    entered_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    device_id: Mapped[str | None] = mapped_column(String(60))
    generator_run_id: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("generator_runs.id")
    )

    status: Mapped[ObservationStatus] = mapped_column(
        SAEnum(ObservationStatus, name="observation_status", native_enum=True),
        nullable=False,
        default=ObservationStatus.FINAL,
    )
    error_reason: Mapped[str | None] = mapped_column(Text)

    # e.g. ["high"], ["critical"] - possible-but-abnormal values are
    # accepted and flagged, never rejected (see fhir/validators.py).
    flags: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    panel_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), nullable=False, default=uuid.uuid4
    )
    fhir_json: Mapped[dict | None] = mapped_column(JSONB)

    patient: Mapped["Patient"] = relationship(foreign_keys=[patient_id])  # noqa: F821
    entered_by: Mapped["User | None"] = relationship(foreign_keys=[entered_by_user_id])  # noqa: F821
    generator_run: Mapped["GeneratorRun | None"] = relationship()  # noqa: F821

    def __repr__(self) -> str:  # pragma: no cover - debugging aid only
        return f"<Observation {self.name}={self.value_num or self.value_text} {self.unit or ''}>"
