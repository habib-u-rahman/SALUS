"""Sepsis risk scores with their confidence, the qSOFA baseline computed on
the same readings, and the per-factor contributions that explain the
score (the raw material of every alert's reasoning trace).

Belongs to: Module 2 Sepsis Prediction.
"""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Index, Integer, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class Prediction(Base, TimestampMixin):
    __tablename__ = "predictions"
    __table_args__ = (Index("ix_predictions_patient_time", "patient_id", "scored_at"),)

    patient_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("patients.id", ondelete="CASCADE"), nullable=False
    )
    risk_score: Mapped[float] = mapped_column(Float, nullable=False)  # 0..1
    confidence: Mapped[float] = mapped_column(Float, nullable=False)  # 0..1
    model_name: Mapped[str] = mapped_column(String(40), nullable=False)
    model_version: Mapped[str] = mapped_column(String(40), nullable=False)
    # Baselines computed on the very same window, for honest comparison.
    qsofa_score: Mapped[int] = mapped_column(Integer, nullable=False)
    news2_score: Mapped[int] = mapped_column(Integer, nullable=False)
    contributions: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    # Time of the latest reading the score is based on (the "as of" time).
    scored_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    window_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    observation_count: Mapped[int] = mapped_column(Integer, nullable=False)
    runtime_ms: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
