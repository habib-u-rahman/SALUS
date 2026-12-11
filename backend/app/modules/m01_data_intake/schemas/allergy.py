"""Pydantic schemas for a patient's known allergies.

Belongs to: Module 1 Data Intake.
"""

import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class AllergyCreate(BaseModel):
    substance: str = Field(min_length=2, max_length=120)
    rxcui: str | None = None
    reaction: str | None = None
    severity: str | None = None  # mild | moderate | severe


class AllergyUpdate(BaseModel):
    reaction: str | None = None
    severity: str | None = None
    status: str | None = None  # active | resolved


class AllergyOut(BaseModel):
    id: uuid.UUID
    patient_id: uuid.UUID
    substance: str
    rxcui: str | None
    reaction: str | None
    severity: str | None
    status: str
    recorded_at: datetime

    model_config = {"from_attributes": True}
