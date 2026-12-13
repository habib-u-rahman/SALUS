"""A single run of the demo generator against one patient: which scenario,
how fast, and its progress/outcome - lets the "Demo" screen list/stop runs
and lets the runner resume reporting progress after a restart.

Belongs to: Module 1 Data Intake.
"""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy import Enum as SAEnum
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin
from app.modules.m01_data_intake.models.enums import GeneratorRunStatus


class GeneratorRun(Base, TimestampMixin):
    __tablename__ = "generator_runs"

    scenario: Mapped[str] = mapped_column(String(60), nullable=False)
    patient_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("patients.id"), nullable=False
    )
    speed_factor: Mapped[float] = mapped_column(Float, nullable=False, default=240.0)
    interval_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=15)
    # The scenario's "hour 0" in wall-clock time - lets every generated
    # reading's relative offset be turned into a real effective_at.
    sim_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    seed: Mapped[int | None] = mapped_column(Integer)
    # Only used by scenario="physionet_replay" - the .psv file to replay.
    source_path: Mapped[str | None] = mapped_column(String(300))

    status: Mapped[GeneratorRunStatus] = mapped_column(
        SAEnum(GeneratorRunStatus, name="generator_run_status", native_enum=True),
        nullable=False,
        default=GeneratorRunStatus.RUNNING,
    )
    started_by: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    readings_sent: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error: Mapped[str | None] = mapped_column(Text)

    patient: Mapped["Patient"] = relationship()  # noqa: F821

    def __repr__(self) -> str:  # pragma: no cover - debugging aid only
        return f"<GeneratorRun {self.scenario} status={self.status.value}>"
