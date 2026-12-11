"""Pydantic schemas for reminders and the dose history/adherence they
produce (Figma 14).

Belongs to: Module 7 Patient Portal.
"""

import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class ReminderCreate(BaseModel):
    medication_id: uuid.UUID
    times: list[str] = Field(min_length=1)  # ["08:30", "20:30"]
    days_of_week: list[int] | None = None  # default: every day
    timing_note: str | None = None


class ReminderUpdate(BaseModel):
    times: list[str] | None = None
    days_of_week: list[int] | None = None
    timing_note: str | None = None
    active: bool | None = None


class ReminderOut(BaseModel):
    id: uuid.UUID | None  # None for a when-needed medicine with no reminder row
    medication_id: uuid.UUID
    medicine_name: str
    times: list[str]
    days_of_week: list[int]
    timing_note: str | None
    active: bool
    is_prn: bool  # true for a when-needed medicine ("taken only when needed")


class DoseLogRequest(BaseModel):
    medication_id: uuid.UUID
    taken_at: datetime | None = None


class DoseOut(BaseModel):
    id: uuid.UUID
    medication_id: uuid.UUID
    medicine_name: str
    due_at: datetime
    status: str
    responded_at: datetime | None

    model_config = {"from_attributes": True}


class AdherenceDayOut(BaseModel):
    date: str  # ISO date
    label: str  # "Mon", ..., "Today"
    had_missed: bool
    in_progress: bool


class AdherenceWeekOut(BaseModel):
    percent: int
    taken: int
    total: int
    days: list[AdherenceDayOut]
    missed_doses: list[DoseOut]
