"""Pydantic schemas for the admin "Account requests" screens (Figma 32/33):
list/search with counts, the single-request review view with automatic
checks and permissions, and the approve/reject/request-info actions.

Belongs to: Module 10 Admin Panel.
"""

import uuid
from datetime import datetime

from pydantic import BaseModel, EmailStr, field_validator

from app.modules.m09_auth_rbac.schemas.validators import (
    normalize_mobile_number,
    validate_full_name,
)


class AccountRequestListItem(BaseModel):
    id: uuid.UUID
    full_name: str
    email: str
    role: str
    ward: str | None = None
    licence: str | None = None
    signed_up_at: datetime
    checks_passed: int
    checks_total: int
    checks_label: str
    status: str


class AccountRequestCounts(BaseModel):
    waiting: int
    approved: int
    rejected: int


class AccountRequestListResponse(BaseModel):
    items: list[AccountRequestListItem]
    counts: AccountRequestCounts
    total: int
    page: int
    page_size: int


class CheckResult(BaseModel):
    passed: bool
    detail: str | None = None
    at: datetime | None = None
    domain: str | None = None


class AccountRequestDetail(BaseModel):
    id: uuid.UUID
    full_name: str
    email: str
    mobile_number: str
    role: str
    ward: str | None = None
    ward_id: uuid.UUID | None = None
    licence_type: str | None = None
    licence_number: str | None = None
    status: str
    signed_up_at: datetime
    permissions: list[str]
    checks: dict[str, CheckResult]
    checks_passed: int
    checks_total: int
    review_note: str | None = None
    rejection_reason: str | None = None
    info_request_message: str | None = None


class AccountRequestUpdateRequest(BaseModel):
    full_name: str | None = None
    email: EmailStr | None = None
    mobile_number: str | None = None
    licence_number: str | None = None
    role: str | None = None
    ward_id: uuid.UUID | None = None

    @field_validator("full_name")
    @classmethod
    def _full_name(cls, v: str | None) -> str | None:
        return validate_full_name(v) if v is not None else v

    @field_validator("email")
    @classmethod
    def _lowercase_email(cls, v) -> str | None:
        return v.lower() if v is not None else v

    @field_validator("mobile_number")
    @classmethod
    def _mobile(cls, v: str | None) -> str | None:
        return normalize_mobile_number(v) if v is not None else v


class ApproveRequest(BaseModel):
    role: str | None = None
    ward_id: uuid.UUID | None = None
    note: str | None = None


class RejectRequest(BaseModel):
    reason: str
    note: str | None = None


class RequestInfoRequest(BaseModel):
    message: str


class RecentDecisionItem(BaseModel):
    id: uuid.UUID
    full_name: str
    role: str
    decision: str
    decided_at: datetime
    decided_by: str | None = None
