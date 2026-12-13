"""Pydantic schemas for linking patient and family member accounts
(Figma 16).

Belongs to: Module 7 Patient Portal.
"""

import uuid
from datetime import date, datetime

from pydantic import BaseModel, Field, field_validator


class FamilyInviteCreate(BaseModel):
    contact: str = Field(min_length=3)  # email or 03XX mobile number
    relationship: str
    can_view_medicines: bool = True
    can_get_reminders: bool = False


class FamilyInviteAction(BaseModel):
    """No body needed - token comes from the URL - kept for symmetry with
    other POST endpoints and so a client can send `{}` without a 422."""


class DependentCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    date_of_birth: date
    sex: str
    relationship: str

    @field_validator("date_of_birth")
    @classmethod
    def _not_in_future(cls, value: date) -> date:
        if value > date.today():
            raise ValueError("date_of_birth cannot be in the future.")
        return value


class CaredForPersonOut(BaseModel):
    patient_id: uuid.UUID
    link_id: uuid.UUID
    full_name: str
    relationship: str
    age_years: int
    next_dose_text: str | None
    open_warnings_count: int
    is_dependent: bool  # no user account of their own
    medicines_total: int


class PendingInviteOut(BaseModel):
    link_id: uuid.UUID
    contact: str | None
    relationship: str
    invited_at: datetime | None


class ReceivedInviteOut(BaseModel):
    """No token here - family_links only ever stores its hash (same
    pattern as Module 9's password-reset tokens). The plaintext token was
    emailed, and also placed in this invite's Notification.data so the
    in-app "Accept" button has something to call
    POST /family/invites/{token}/accept with."""

    link_id: uuid.UUID
    from_name: str
    relationship: str
    invited_at: datetime | None


class FamilyHomeOut(BaseModel):
    cared_for: list[CaredForPersonOut]
    invites_sent: list[PendingInviteOut]
    invites_received: list[ReceivedInviteOut]
