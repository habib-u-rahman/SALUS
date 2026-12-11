"""Pydantic schemas for the add-by-photo flow (Figma 11, 12).

Belongs to: Module 7 Patient Portal.
"""

import uuid

from pydantic import BaseModel


class CandidateOut(BaseModel):
    brand: str
    generic: str
    strength: str | None
    form: str | None
    frequency: str | None
    confidence: float


class ScanOut(BaseModel):
    id: uuid.UUID
    patient_id: uuid.UUID
    kind: str
    status: str
    raw_text: str | None
    candidates: list[CandidateOut]

    model_config = {"from_attributes": True}
