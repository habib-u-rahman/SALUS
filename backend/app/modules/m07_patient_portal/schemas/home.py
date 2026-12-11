"""Pydantic schemas for the portal home screen (Figma 09).

Belongs to: Module 7 Patient Portal.
"""

import uuid
from datetime import date

from pydantic import BaseModel


class TodayDoseOut(BaseModel):
    scheduled_dose_id: uuid.UUID
    time: str  # "08:30"
    medicine_name: str
    dose_text: str
    timing_note: str | None
    status: str


class PrescriberGroupOut(BaseModel):
    label: str  # "Dr. Imran Qureshi · Diabetes clinic" or "Added by me"
    count: int


class HomeOut(BaseModel):
    full_name: str
    greeting: str  # "Good morning"
    date: date
    open_warnings_count: int
    top_warning_title: str | None
    today_doses: list[TodayDoseOut]
    today_taken: int
    today_total: int
    medicines_total: int
    prescriber_groups: list[PrescriberGroupOut]
    unread_notifications: int
