"""Pydantic schemas for medicine safety warnings (Figma 09, 13).

Belongs to: Module 7 Patient Portal.
"""

import uuid
from datetime import datetime

from pydantic import BaseModel


class WarningMedicineRef(BaseModel):
    id: uuid.UUID
    brand_name: str
    added_by: str  # doctor name, "Added by me", or another family member's name


class WarningOut(BaseModel):
    id: uuid.UUID
    patient_id: uuid.UUID
    kind: str
    severity: str
    title: str
    what_it_means: str
    what_you_can_do: list[str]
    get_help_if: str | None
    sources: list[dict]
    status: str
    checked_at: datetime
    acknowledged_at: datetime | None
    medicine_a: WarningMedicineRef
    medicine_b: WarningMedicineRef | None
