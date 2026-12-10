"""Pydantic schemas for registration (discriminated union on "role"),
email verification, login, token refresh, and forgot/reset password -
one schema per Figma screen 01-08.

Belongs to: Module 9 Login & Role-Based Access.
"""

import uuid
from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator

from app.modules.m09_auth_rbac.models.enums import Gender
from app.modules.m09_auth_rbac.schemas.validators import (
    normalize_mobile_number,
    validate_date_of_birth,
    validate_full_name,
    validate_password_strength,
    validate_pmdc_number,
    validate_staff_id,
)


class _RegisterBase(BaseModel):
    full_name: str
    email: EmailStr
    mobile_number: str
    password: str
    confirm_password: str

    @field_validator("full_name")
    @classmethod
    def _full_name(cls, v: str) -> str:
        return validate_full_name(v)

    @field_validator("email")
    @classmethod
    def _lowercase_email(cls, v: str) -> str:
        return v.lower()

    @field_validator("mobile_number")
    @classmethod
    def _mobile(cls, v: str) -> str:
        return normalize_mobile_number(v)

    @model_validator(mode="after")
    def _check_passwords(self) -> "_RegisterBase":
        local_part = self.email.split("@", 1)[0]
        validate_password_strength(self.password, email_local_part=local_part)
        if self.password != self.confirm_password:
            raise ValueError("confirm_password does not match password.")
        return self


class PatientRegister(_RegisterBase):
    role: Literal["patient"]
    date_of_birth: date
    gender: Gender
    accepted_disclaimer: bool

    @field_validator("date_of_birth")
    @classmethod
    def _dob(cls, v: date) -> date:
        return validate_date_of_birth(v)

    @field_validator("accepted_disclaimer")
    @classmethod
    def _must_accept_disclaimer(cls, v: bool) -> bool:
        if not v:
            raise ValueError(
                "You must confirm you understand SALUS gives guidance only."
            )
        return v


class DoctorRegister(_RegisterBase):
    role: Literal["doctor"]
    pmdc_number: str
    department_id: uuid.UUID
    accepted_terms: bool

    @field_validator("pmdc_number")
    @classmethod
    def _pmdc(cls, v: str) -> str:
        return validate_pmdc_number(v)

    @field_validator("accepted_terms")
    @classmethod
    def _must_accept_terms(cls, v: bool) -> bool:
        if not v:
            raise ValueError("You must agree to the Terms and Privacy Policy.")
        return v


class NurseRegister(_RegisterBase):
    role: Literal["nurse"]
    staff_id: str
    ward_id: uuid.UUID
    accepted_terms: bool

    @field_validator("staff_id")
    @classmethod
    def _staff_id(cls, v: str) -> str:
        return validate_staff_id(v)

    @field_validator("accepted_terms")
    @classmethod
    def _must_accept_terms(cls, v: bool) -> bool:
        if not v:
            raise ValueError("You must agree to the Terms and Privacy Policy.")
        return v


RegisterRequest = Annotated[
    PatientRegister | DoctorRegister | NurseRegister, Field(discriminator="role")
]


class RegisterResponse(BaseModel):
    user_id: uuid.UUID
    email: str
    status: str
    next: str = "verify_email"
    resend_available_in: int = 60


class VerifyEmailRequest(BaseModel):
    email: EmailStr
    code: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")

    @field_validator("email")
    @classmethod
    def _lowercase_email(cls, v: str) -> str:
        return v.lower()


class ResendCodeRequest(BaseModel):
    email: EmailStr

    @field_validator("email")
    @classmethod
    def _lowercase_email(cls, v: str) -> str:
        return v.lower()


class GenericMessageResponse(BaseModel):
    message: str


class UserSummary(BaseModel):
    id: uuid.UUID
    full_name: str
    email: str
    role: str
    status: str
    ward: str | None = None

    model_config = {"from_attributes": True}


class LoginRequest(BaseModel):
    email: EmailStr
    password: str
    remember_me: bool = False

    @field_validator("email")
    @classmethod
    def _lowercase_email(cls, v: str) -> str:
        return v.lower()


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int
    user: UserSummary


class VerifyEmailResponse(BaseModel):
    """Patients auto-sign-in on verification (tokens present); staff move
    to pending_approval instead (tokens absent, next=account_under_review)."""

    status: str
    next: str
    access_token: str | None = None
    refresh_token: str | None = None
    token_type: Literal["bearer"] | None = None
    expires_in: int | None = None
    user: UserSummary | None = None


class RefreshRequest(BaseModel):
    refresh_token: str


class LogoutRequest(BaseModel):
    refresh_token: str


class ForgotPasswordRequest(BaseModel):
    email: EmailStr

    @field_validator("email")
    @classmethod
    def _lowercase_email(cls, v: str) -> str:
        return v.lower()


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str
    confirm_new_password: str

    @model_validator(mode="after")
    def _check_passwords(self) -> "ResetPasswordRequest":
        validate_password_strength(self.new_password)
        if self.new_password != self.confirm_new_password:
            raise ValueError("confirm_new_password does not match new_password.")
        return self


class WardOption(BaseModel):
    id: uuid.UUID
    name: str

    model_config = {"from_attributes": True}


class AuthOptionsResponse(BaseModel):
    genders: list[str]
    departments: list[WardOption]
    wards: list[WardOption]
