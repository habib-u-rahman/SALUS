"""Pydantic schemas for submitting and returning vital sign / lab readings
(Figma 20 "Record readings" and 21 "Patient timeline").

Belongs to: Module 1 Data Intake.
"""

import uuid
from datetime import datetime

from pydantic import BaseModel, Field, model_validator


class ReadingsRequest(BaseModel):
    """One nurse "Save" - every value is optional, but at least one must be
    given. Shared by both /readings/check (validate only) and /readings
    (validate + save)."""

    heart_rate: float | None = None
    systolic_bp: float | None = None
    diastolic_bp: float | None = None
    temperature: float | None = None
    temperature_unit: str = "C"  # "C" | "F"
    respiratory_rate: float | None = None
    spo2: float | None = None
    consciousness: str | None = None  # alert | confused | voice | pain | unresponsive
    supplemental_oxygen: bool = False
    measured_at: datetime | None = None

    @model_validator(mode="after")
    def _at_least_one_value(self) -> "ReadingsRequest":
        values = (
            self.heart_rate, self.systolic_bp, self.diastolic_bp, self.temperature,
            self.respiratory_rate, self.spo2, self.consciousness,
        )
        if all(v is None for v in values):
            raise ValueError("At least one value is required.")
        if (self.systolic_bp is None) != (self.diastolic_bp is None):
            raise ValueError("Systolic and diastolic blood pressure must be given together.")
        return self


class FieldResult(BaseModel):
    key: str
    value: float
    unit: str
    flags: list[str]
    label: str


class News2Breakdown(BaseModel):
    total: int
    parts: dict[str, int]
    red_flags: list[str]
    risk_band: str


class ReadingsCheckResponse(BaseModel):
    fields: list[FieldResult]
    out_of_range_count: int
    out_of_range_total: int
    summary: str
    news2: News2Breakdown | None = None


class ObservationOut(BaseModel):
    id: uuid.UUID
    name: str
    code: str
    category: str
    value_num: float | None
    value_text: str | None
    unit: str | None
    flags: list[str]
    effective_at: datetime
    source: str
    status: str

    model_config = {"from_attributes": True}


class ReadingsSaveResponse(BaseModel):
    panel_id: uuid.UUID
    observations: list[ObservationOut]
    news2: News2Breakdown | None = None
    saved_at: datetime
    saved_by: str


class LabResultIn(BaseModel):
    name: str
    value: float
    unit: str
    measured_at: datetime | None = None


class LabsRequest(BaseModel):
    results: list[LabResultIn] = Field(min_length=1)


class LatestObservationOut(BaseModel):
    name: str
    code: str
    value_num: float | None
    value_text: str | None
    unit: str | None
    flags: list[str]
    effective_at: datetime
    age_seconds: float


class VitalsSeriesPoint(BaseModel):
    effective_at: datetime
    value: float


class VitalsSeriesOut(BaseModel):
    name: str
    unit: str | None
    points: list[VitalsSeriesPoint]


class EnteredInErrorRequest(BaseModel):
    reason: str = Field(min_length=3, max_length=300)
