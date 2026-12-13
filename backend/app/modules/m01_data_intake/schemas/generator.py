"""Pydantic schemas for the demo generator API.

Belongs to: Module 1 Data Intake.
"""

import uuid
from datetime import datetime

from pydantic import BaseModel, Field, model_validator


class ScenarioOut(BaseModel):
    key: str
    description: str
    duration_hours: float


class GeneratorRunCreate(BaseModel):
    scenario: str
    patient_id: uuid.UUID | None = None
    create_patient: bool = False
    speed_factor: float = Field(240.0, ge=1, le=600)
    interval_minutes: int = Field(15, ge=1, le=120)
    seed: int | None = None
    physionet_path: str | None = None

    @model_validator(mode="after")
    def _patient_target(self) -> "GeneratorRunCreate":
        if not self.create_patient and self.patient_id is None:
            raise ValueError("Provide patient_id, or set create_patient=true.")
        return self


class GeneratorRunOut(BaseModel):
    id: uuid.UUID
    scenario: str
    patient_id: uuid.UUID
    speed_factor: float
    interval_minutes: int
    status: str
    started_by: uuid.UUID | None
    started_at: datetime
    finished_at: datetime | None
    readings_sent: int
    error: str | None

    model_config = {"from_attributes": True}
