"""Tests that role checks are enforced server-side, e.g. a nurse cannot
call an admin-only route even with a valid token, and a token for a
no-longer-active account is rejected.

Belongs to: Module 9 Login & Role-Based Access.
"""

import pytest

from app.core.errors import AppError
from app.modules.m09_auth_rbac.models.enums import UserRole, UserStatus
from app.modules.m09_auth_rbac.models.user import User
from app.modules.m09_auth_rbac.permissions import permissions_for_role, require_permission
from app.modules.m09_auth_rbac.security import create_access_token
from tests.helpers import (
    STRONG_PASSWORD,
    code_sent_to,
    doctor_payload,
    nurse_payload,
    unique_mobile,
)


def test_no_token_is_rejected(client):
    response = client.get("/api/v1/users/me")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "invalid_credentials"


def test_nurse_cannot_call_admin_endpoint(client, outbox, ward, db_session):
    from app.modules.m09_auth_rbac.models.staff_profile import StaffProfile

    client.post("/api/v1/auth/register", json=nurse_payload("nursecheck@example.com", unique_mobile(), str(ward.id)))
    code = code_sent_to(outbox, "nursecheck@example.com")
    client.post("/api/v1/auth/verify-email", json={"email": "nursecheck@example.com", "code": code})

    # approve her directly (bypassing the admin API, which we're testing is locked out of)
    nurse = db_session.query(User).filter(User.email == "nursecheck@example.com").one()
    nurse.status = UserStatus.ACTIVE
    db_session.query(StaffProfile).filter(StaffProfile.user_id == nurse.id).update({"reviewed_at": None})
    db_session.flush()

    login = client.post(
        "/api/v1/auth/login", json={"email": "nursecheck@example.com", "password": STRONG_PASSWORD}
    ).json()

    response = client.get(
        "/api/v1/admin/account-requests", headers={"Authorization": f"Bearer {login['access_token']}"}
    )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "forbidden"


def test_doctor_cannot_call_admin_endpoint(client, outbox, ward, db_session):
    client.post("/api/v1/auth/register", json=doctor_payload("doctorcheck@example.com", unique_mobile(), str(ward.id)))
    code = code_sent_to(outbox, "doctorcheck@example.com")
    client.post("/api/v1/auth/verify-email", json={"email": "doctorcheck@example.com", "code": code})

    doctor = db_session.query(User).filter(User.email == "doctorcheck@example.com").one()
    doctor.status = UserStatus.ACTIVE
    db_session.flush()

    login = client.post(
        "/api/v1/auth/login", json={"email": "doctorcheck@example.com", "password": STRONG_PASSWORD}
    ).json()

    response = client.patch(
        "/api/v1/admin/users/00000000-0000-0000-0000-000000000000",
        json={"status": "suspended"},
        headers={"Authorization": f"Bearer {login['access_token']}"},
    )
    assert response.status_code == 403


def test_inactive_status_token_is_rejected(client, db_session):
    from datetime import UTC, datetime

    from app.modules.m09_auth_rbac.security import hash_password

    user = User(
        full_name="Suspended User",
        email="rolecheck-suspended@example.com",
        mobile_number=unique_mobile(),
        password_hash=hash_password(STRONG_PASSWORD),
        role=UserRole.PATIENT,
        status=UserStatus.SUSPENDED,
        email_verified_at=datetime.now(UTC),
    )
    db_session.add(user)
    db_session.flush()

    token, _ = create_access_token(str(user.id), "patient")
    response = client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "account_not_active"


def test_permissions_for_role_matrix():
    assert "approve_treatment_plans" in permissions_for_role("doctor")
    assert "approve_treatment_plans" not in permissions_for_role("nurse")
    assert "manage_accounts" in permissions_for_role("admin")
    assert "view_own_record" in permissions_for_role("patient")


class _FakeUser:
    def __init__(self, role: UserRole) -> None:
        self.role = role


def test_require_permission_allows_role_with_permission():
    dependency = require_permission("approve_treatment_plans")
    doctor = _FakeUser(UserRole.DOCTOR)
    assert dependency(current_user=doctor) is doctor


def test_require_permission_blocks_role_without_permission():
    dependency = require_permission("approve_treatment_plans")
    nurse = _FakeUser(UserRole.NURSE)
    with pytest.raises(AppError) as exc_info:
        dependency(current_user=nurse)
    assert exc_info.value.code == "forbidden"
