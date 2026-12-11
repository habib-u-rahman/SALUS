"""Pydantic schemas for the combined medicine list (Figma 09, 10, 12).

Belongs to: Module 7 Patient Portal.
"""

import uuid
from datetime import date

from pydantic import BaseModel, Field, model_validator


class MedicineCreate(BaseModel):
    brand_name: str = Field(min_length=1, max_length=120)
    generic_name: str = Field(min_length=1, max_length=120)
    rxcui: str | None = None
    strength: str | None = None
    form: str
    dose_text: str = Field(min_length=1, max_length=80)
    frequency: str
    frequency_note: str | None = None
    timing: str = "any"
    # Exactly one of: prescriber_user_id (one of my doctors), a free-text
    # prescriber_name+clinic (a doctor outside SALUS), or neither (added
    # by me) - prescriber_type below says which.
    prescriber_type: str
    prescriber_user_id: uuid.UUID | None = None
    prescriber_name: str | None = None
    prescriber_clinic: str | None = None
    start_date: date | None = None
    notes: str | None = None
    scan_id: uuid.UUID | None = None

    @model_validator(mode="after")
    def _prescriber_shape(self) -> "MedicineCreate":
        if self.prescriber_type == "salus_doctor" and self.prescriber_user_id is None:
            raise ValueError("prescriber_user_id is required when prescriber_type is salus_doctor.")
        if self.prescriber_type == "external" and not self.prescriber_name:
            raise ValueError("prescriber_name is required when prescriber_type is external.")
        return self


class MedicineUpdate(BaseModel):
    dose_text: str | None = None
    frequency: str | None = None
    frequency_note: str | None = None
    timing: str | None = None
    notes: str | None = None


class StopMedicineRequest(BaseModel):
    reason: str | None = None


class MedicineListRow(BaseModel):
    id: uuid.UUID
    brand_name: str
    display_name: str  # "Metformin 500 mg tablet"
    dose_text: str
    how_often: str  # "Twice daily, with meals"
    prescribed_by: str  # doctor name or "Added by me"
    safety: str  # current_safety
    status: str

    model_config = {"from_attributes": True}


class MedicineOut(BaseModel):
    id: uuid.UUID
    patient_id: uuid.UUID
    brand_name: str
    generic_name: str
    rxcui: str | None
    strength: str | None
    form: str
    dose_text: str
    frequency: str
    frequency_note: str | None
    timing: str
    prescriber_type: str
    prescriber_user_id: uuid.UUID | None
    prescriber_name: str | None
    prescriber_clinic: str | None
    start_date: date
    end_date: date | None
    status: str
    stopped_reason: str | None
    source: str
    notes: str | None
    current_safety: str
    can_edit: bool

    model_config = {"from_attributes": True}


class PrescriberOut(BaseModel):
    user_id: uuid.UUID
    full_name: str
    clinic: str | None


class BrandSearchResult(BaseModel):
    brand_name: str
    generic_name: str
    strength: str | None
    form: str | None


class PortalOptionsOut(BaseModel):
    forms: list[str]
    frequencies: list[str]
    timings: list[str]
    relationships: list[str]
