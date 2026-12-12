"""Schemas for the dashboard views: patient summaries (latest vitals,
latest risk, open alert, nurse), the patient record, nurse assignment,
and the combined timeline.

Belongs to: Module 8 Doctor & Nurse Dashboard.
"""

import uuid
from datetime import date, datetime

from pydantic import BaseModel


class StaffRef(BaseModel):
    id: uuid.UUID
    full_name: str


class LatestReading(BaseModel):
    value: float | None
    text: str | None = None
    unit: str
    flags: list[str] = []
    recorded_at: datetime


class RiskSummary(BaseModel):
    risk_score: float
    confidence: float
    model_name: str
    qsofa_score: int
    news2_score: int
    scored_at: datetime
    change_1h: float | None = None


class OpenAlertRef(BaseModel):
    id: uuid.UUID
    severity: str
    status: str
    risk_score: float
    raised_at: datetime


class GeneratorRef(BaseModel):
    """A demo generator run currently feeding this patient (Module 1)."""

    id: uuid.UUID
    scenario: str
    speed_factor: float
    readings_sent: int
    started_at: datetime


class PatientSummary(BaseModel):
    id: uuid.UUID
    mrn: str
    full_name: str
    age: int
    sex: str
    ward: str | None = None
    ward_id: uuid.UUID | None = None
    bed: str | None = None
    status: str
    admitted_at: datetime
    admission_reason: str | None = None
    is_simulated: bool
    attending_doctor: StaffRef | None = None
    nurse: StaffRef | None = None
    assigned_to_me: bool = False
    latest_risk: RiskSummary | None = None
    latest_vitals: dict[str, LatestReading] = {}
    open_alert: OpenAlertRef | None = None
    generator_run: GeneratorRef | None = None


class PatientDetail(PatientSummary):
    date_of_birth: date
    weight_kg: float | None = None
    has_portal_account: bool


class AssignNurseRequest(BaseModel):
    nurse_id: uuid.UUID


class TimelineEvent(BaseModel):
    at: datetime
    type: str
    title: str
    detail: str | None = None
    severity: str | None = None
    ref_id: uuid.UUID | None = None
