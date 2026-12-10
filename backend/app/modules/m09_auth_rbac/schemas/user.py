"""Pydantic schemas for the current-user profile endpoints (GET/PATCH
/users/me, change-password). Registration/login schemas live in
schemas/auth.py.

Belongs to: Module 9 Login & Role-Based Access.
"""

import uuid
from datetime import datetime

from pydantic import BaseModel, field_validator, model_validator

from app.modules.m09_auth_rbac.schemas.validators import (
    normalize_mobile_number,
    validate_full_name,
    validate_password_strength,
)


class UserMeResponse(BaseModel):
    id: uuid.UUID
    full_name: str
    email: str
    mobile_number: str
    role: str
    status: str
    email_verified_at: datetime | None
    ward: str | None = None

    model_config = {"from_attributes": True}


class UserUpdateRequest(BaseModel):
    full_name: str | None = None
    mobile_number: str | None = None

    @field_validator("full_name")
    @classmethod
    def _full_name(cls, v: str | None) -> str | None:
        return validate_full_name(v) if v is not None else v

    @field_validator("mobile_number")
    @classmethod
    def _mobile(cls, v: str | None) -> str | None:
        return normalize_mobile_number(v) if v is not None else v


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str
    confirm_new_password: str

    @model_validator(mode="after")
    def _check_passwords(self) -> "ChangePasswordRequest":
        validate_password_strength(self.new_password)
        if self.new_password != self.confirm_new_password:
            raise ValueError("confirm_new_password does not match new_password.")
        if self.new_password == self.current_password:
            raise ValueError("New password must be different from your current password.")
        return self

