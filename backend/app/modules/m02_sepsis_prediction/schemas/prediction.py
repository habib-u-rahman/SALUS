"""Response schemas for sepsis risk predictions and the early-warning
comparison against the bedside rules.

Belongs to: Module 2 Sepsis Prediction.
"""

import uuid
from datetime import datetime

from pydantic import BaseModel


class PredictionOut(BaseModel):
    id: uuid.UUID
    risk_score: float
    confidence: float
    model_name: str
    model_version: str
    qsofa_score: int
    news2_score: int
    scored_at: datetime
    observation_count: int


class PredictionDetail(PredictionOut):
    contributions: dict
    window_start: datetime
    runtime_ms: float


class EarlyWarningComparison(BaseModel):
    """When each method first flagged the patient, and how much earlier
    the SALUS model was than the standard bedside rules."""

    threshold: float
    model_first_alert_at: datetime | None = None
    qsofa_first_positive_at: datetime | None = None
    news2_first_high_at: datetime | None = None
    lead_over_qsofa_hours: float | None = None
    lead_over_news2_hours: float | None = None


class ModelInfo(BaseModel):
    name: str
    version: str
    window_hours: int
    description: str
    threshold: float


def prediction_to_out(p, detail: bool = False):
    data = dict(
        id=p.id,
        risk_score=p.risk_score,
        confidence=p.confidence,
        model_name=p.model_name,
        model_version=p.model_version,
        qsofa_score=p.qsofa_score,
        news2_score=p.news2_score,
        scored_at=p.scored_at,
        observation_count=p.observation_count,
    )
    if detail:
        return PredictionDetail(
            **data, contributions=p.contributions, window_start=p.window_start, runtime_ms=p.runtime_ms
        )
    return PredictionOut(**data)
