"""Pydantic schemas for alerts: list item / detail output, and the
acknowledge / escalate / resolve request bodies.

Belongs to: Module 8 Doctor & Nurse Dashboard.
"""

import uuid
from datetime import datetime

from pydantic import BaseModel, Field, field_validator


class AlertPatientRef(BaseModel):
    id: uuid.UUID
    full_name: str
    mrn: str
    bed: str | None = None
    ward: str | None = None


class AlertOut(BaseModel):
    id: uuid.UUID
    patient: AlertPatientRef
    kind: str
    severity: str
    status: str
    title: str
    summary: str
    risk_score: float
    peak_risk_score: float
    threshold: float
    raised_at: datetime
    last_seen_at: datetime
    occurrence_count: int
    acknowledged_at: datetime | None = None
    acknowledged_by: str | None = None
    escalated_at: datetime | None = None
    escalated_by: str | None = None
    escalation_note: str | None = None
    resolved_at: datetime | None = None
    resolved_by: str | None = None
    resolution_note: str | None = None


class AlertDetail(AlertOut):
    reasoning_trace: dict


class EscalateRequest(BaseModel):
    note: str = Field(default="", max_length=500)


class ResolveRequest(BaseModel):
    note: str = Field(min_length=3, max_length=1000)

    @field_validator("note")
    @classmethod
    def _strip(cls, v: str) -> str:
        v = v.strip()
        if len(v) < 3:
            raise ValueError("Write a short note on what was done.")
        return v


def _name(user) -> str | None:
    return user.full_name if user is not None else None


def alert_to_out(alert, detail: bool = False, users: dict | None = None) -> AlertOut:
    """Build the output schema. `users` maps user id -> User for the
    acknowledged/escalated/resolved-by names (looked up lazily if absent)."""
    from sqlalchemy.orm import object_session

    from app.modules.m09_auth_rbac.models.user import User

    session = object_session(alert)
    users = users or {}

    def who(user_id):
        if user_id is None:
            return None
        if user_id not in users and session is not None:
            users[user_id] = session.get(User, user_id)
        return _name(users.get(user_id))

    patient = alert.patient
    data = dict(
        id=alert.id,
        patient=AlertPatientRef(
            id=patient.id,
            full_name=patient.full_name,
            mrn=patient.mrn,
            bed=patient.bed.label if patient.bed else None,
            ward=patient.ward.name if patient.ward else None,
        ),
        kind=alert.kind,
        severity=alert.severity.value,
        status=alert.status.value,
        title=alert.title,
        summary=alert.summary,
        risk_score=alert.risk_score,
        peak_risk_score=alert.peak_risk_score,
        threshold=alert.threshold,
        raised_at=alert.raised_at,
        last_seen_at=alert.last_seen_at,
        occurrence_count=alert.occurrence_count,
        acknowledged_at=alert.acknowledged_at,
        acknowledged_by=who(alert.acknowledged_by),
        escalated_at=alert.escalated_at,
        escalated_by=who(alert.escalated_by),
        escalation_note=alert.escalation_note,
        resolved_at=alert.resolved_at,
        resolved_by=who(alert.resolved_by),
        resolution_note=alert.resolution_note,
    )
    if detail:
        return AlertDetail(**data, reasoning_trace=alert.reasoning_trace)
    return AlertOut(**data)
