"""Pydantic schemas for GET/PATCH /admin/users - broader account
management than the one-time "Account requests" approval flow.

Belongs to: Module 10 Admin Panel.
"""

import uuid

from pydantic import BaseModel


class AdminUserListItem(BaseModel):
    id: uuid.UUID
    full_name: str
    email: str
    role: str
    status: str
    ward: str | None = None


class AdminUserUpdateRequest(BaseModel):
    role: str | None = None
    ward_id: uuid.UUID | None = None
    status: str | None = None
