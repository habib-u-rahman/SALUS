"""Pydantic schemas for the minimal patient/bed slice Module 1 needs
(admit, list, discharge, bed lookup) - Module 8 owns the full patient
record schema later.

Belongs to: Module 8 Doctor & Nurse Dashboard (minimal slice).
"""

import uuid
from datetime import date, datetime

from pydantic import BaseModel, Field


class AdmitPatientRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    date_of_birth: date
    sex: str
    weight_kg: float | None = None
    ward_id: uuid.UUID
    bed_id: uuid.UUID
    admission_reason: str | None = None
    attending_doctor_id: uuid.UUID | None = None


class PatientOut(BaseModel):
    id: uuid.UUID
    mrn: str
    full_name: str
    date_of_birth: date
    sex: str
    weight_kg: float | None
    ward_id: uuid.UUID
    ward_name: str | None = None
    bed_id: uuid.UUID | None
    bed_label: str | None = None
    admitted_at: datetime
    admission_reason: str | None
    attending_doctor_id: uuid.UUID | None
    attending_doctor_name: str | None = None
    status: str
    discharged_at: datetime | None
    is_simulated: bool

    model_config = {"from_attributes": True}


class PatientListResponse(BaseModel):
    items: list[PatientOut]
    total: int


class BedOut(BaseModel):
    id: uuid.UUID
    ward_id: uuid.UUID
    label: str
    is_icu: bool
    is_occupied: bool

    model_config = {"from_attributes": True}
