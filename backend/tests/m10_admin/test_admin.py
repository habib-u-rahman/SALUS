"""Tests for account approval (Figma 32/33), broader user management, and
the audit log being written on every decision.

Belongs to: Module 10 Admin Panel.
"""

from datetime import UTC, datetime

from app.modules.m09_auth_rbac.models.enums import UserRole, UserStatus
from app.modules.m09_auth_rbac.models.staff_profile import StaffProfile
from app.modules.m09_auth_rbac.models.user import User
from app.modules.m09_auth_rbac.security import hash_password
from app.modules.m10_admin.models.audit_log import AuditLog
from tests.helpers import (
    STRONG_PASSWORD,
    code_sent_to,
    doctor_payload,
    nurse_payload,
    unique_mobile,
)


def _make_admin(db_session, email: str = "test-admin@example.com") -> User:
    admin = User(
        full_name="Test Admin",
        email=email,
        mobile_number=unique_mobile(),
        password_hash=hash_password(STRONG_PASSWORD),
        role=UserRole.ADMIN,
        status=UserStatus.ACTIVE,
        email_verified_at=datetime.now(UTC),
        password_changed_at=datetime.now(UTC),
    )
    db_session.add(admin)
    db_session.flush()
    return admin


def _admin_headers(client, db_session, email: str = "test-admin@example.com") -> dict[str, str]:
    _make_admin(db_session, email)
    login = client.post("/api/v1/auth/login", json={"email": email, "password": STRONG_PASSWORD})
    assert login.status_code == 200, login.json()
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


def _register_pending_doctor(client, outbox, ward, email: str, pmdc: str = "12345-P") -> None:
    client.post("/api/v1/auth/register", json=doctor_payload(email, unique_mobile(), str(ward.id), pmdc=pmdc))
    code = code_sent_to(outbox, email)
    client.post("/api/v1/auth/verify-email", json={"email": email, "code": code})


def test_list_account_requests_counts_and_search(client, outbox, ward, db_session):
    headers = _admin_headers(client, db_session)
    _register_pending_doctor(client, outbox, ward, "waitingdoc1@example.com", pmdc="11111-P")
    _register_pending_doctor(client, outbox, ward, "waitingdoc2@example.com", pmdc="22222-P")

    response = client.get("/api/v1/admin/account-requests?status=waiting", headers=headers)
    assert response.status_code == 200
    body = response.json()
    assert body["counts"]["waiting"] >= 2
    assert len(body["items"]) >= 2

    search = client.get("/api/v1/admin/account-requests?status=waiting&q=11111-P", headers=headers)
    assert search.status_code == 200
    assert all("11111-P" in item["licence"] for item in search.json()["items"])


def test_get_account_request_detail_shows_checks_and_permissions(client, outbox, ward, db_session):
    headers = _admin_headers(client, db_session)
    _register_pending_doctor(client, outbox, ward, "detaildoc@example.com")
    user = db_session.query(User).filter(User.email == "detaildoc@example.com").one()

    response = client.get(f"/api/v1/admin/account-requests/{user.id}", headers=headers)
    assert response.status_code == 200
    body = response.json()
    assert "approve_treatment_plans" in body["permissions"]
    assert body["checks"]["email_verified"]["passed"] is True


def test_approve_account_request_activates_user_and_emails(client, outbox, ward, db_session):
    headers = _admin_headers(client, db_session)
    _register_pending_doctor(client, outbox, ward, "approveme@example.com")
    user = db_session.query(User).filter(User.email == "approveme@example.com").one()

    response = client.post(
        f"/api/v1/admin/account-requests/{user.id}/approve", json={"note": "Looks good"}, headers=headers
    )
    assert response.status_code == 200
    assert response.json()["status"] == "active"

    db_session.refresh(user)
    assert user.status == UserStatus.ACTIVE

    audit_rows = db_session.query(AuditLog).filter(AuditLog.action == "admin.account_approved").all()
    assert any(str(row.entity_id) == str(user.id) for row in audit_rows)

    sent = [e for e in outbox if e["fn"] == "send_approved_email" and e["args"][0] == "approveme@example.com"]
    assert sent

    # now able to sign in
    login = client.post(
        "/api/v1/auth/login", json={"email": "approveme@example.com", "password": STRONG_PASSWORD}
    )
    assert login.status_code == 200


def test_reject_account_request_with_reason(client, outbox, ward, db_session):
    headers = _admin_headers(client, db_session)
    _register_pending_doctor(client, outbox, ward, "rejectme@example.com")
    user = db_session.query(User).filter(User.email == "rejectme@example.com").one()

    response = client.post(
        f"/api/v1/admin/account-requests/{user.id}/reject",
        json={"reason": "Licence could not be confirmed."},
        headers=headers,
    )
    assert response.status_code == 200
    assert response.json()["status"] == "rejected"
    assert response.json()["rejection_reason"] == "Licence could not be confirmed."

    audit_rows = db_session.query(AuditLog).filter(AuditLog.action == "admin.account_rejected").all()
    assert audit_rows


def test_request_more_info(client, outbox, ward, db_session):
    headers = _admin_headers(client, db_session)
    _register_pending_doctor(client, outbox, ward, "needinfo@example.com")
    user = db_session.query(User).filter(User.email == "needinfo@example.com").one()

    response = client.post(
        f"/api/v1/admin/account-requests/{user.id}/request-info",
        json={"message": "Please re-upload your PMDC certificate."},
        headers=headers,
    )
    assert response.status_code == 200
    assert response.json()["status"] == "needs_info"
    assert response.json()["info_request_message"] == "Please re-upload your PMDC certificate."


def test_update_account_request_fields(client, outbox, ward, db_session):
    headers = _admin_headers(client, db_session)
    _register_pending_doctor(client, outbox, ward, "editme@example.com")
    user = db_session.query(User).filter(User.email == "editme@example.com").one()

    response = client.patch(
        f"/api/v1/admin/account-requests/{user.id}",
        json={"full_name": "Corrected Name"},
        headers=headers,
    )
    assert response.status_code == 200
    assert response.json()["full_name"] == "Corrected Name"


def test_update_account_request_conflicts_and_overrides(client, outbox, ward, db_session):
    headers = _admin_headers(client, db_session)
    _register_pending_doctor(client, outbox, ward, "editme2@example.com", pmdc="33333-P")
    other_mobile = unique_mobile()
    _register_pending_doctor(client, outbox, ward, "takenmobile@example.com", pmdc="44444-P")
    user = db_session.query(User).filter(User.email == "editme2@example.com").one()
    taken_user = db_session.query(User).filter(User.email == "takenmobile@example.com").one()

    email_conflict = client.patch(
        f"/api/v1/admin/account-requests/{user.id}",
        json={"email": "takenmobile@example.com"},
        headers=headers,
    )
    assert email_conflict.status_code == 409
    assert email_conflict.json()["error"]["code"] == "email_taken"

    mobile_conflict = client.patch(
        f"/api/v1/admin/account-requests/{user.id}",
        json={"mobile_number": taken_user.mobile_number},
        headers=headers,
    )
    assert mobile_conflict.status_code == 409
    assert mobile_conflict.json()["error"]["code"] == "mobile_taken"

    licence_conflict = client.patch(
        f"/api/v1/admin/account-requests/{user.id}", json={"licence_number": "44444-P"}, headers=headers
    )
    assert licence_conflict.status_code == 409
    assert licence_conflict.json()["error"]["code"] == "licence_taken"

    bad_role = client.patch(
        f"/api/v1/admin/account-requests/{user.id}", json={"role": "not-a-role"}, headers=headers
    )
    assert bad_role.status_code == 422

    import uuid as uuid_module

    bad_ward = client.patch(
        f"/api/v1/admin/account-requests/{user.id}",
        json={"ward_id": str(uuid_module.uuid4())},
        headers=headers,
    )
    assert bad_ward.status_code == 422

    good = client.patch(
        f"/api/v1/admin/account-requests/{user.id}",
        json={"mobile_number": other_mobile, "licence_number": "55555-P"},
        headers=headers,
    )
    assert good.status_code == 200
    assert good.json()["licence_number"] == "55555-P"


def test_approve_with_role_and_ward_override(client, outbox, ward, db_session):
    from app.modules.m08_dashboard.models.ward import Ward, WardKind

    headers = _admin_headers(client, db_session)
    _register_pending_doctor(client, outbox, ward, "overrideme@example.com", pmdc="66666-P")
    user = db_session.query(User).filter(User.email == "overrideme@example.com").one()

    other_ward = Ward(name="Override Ward", code="OV", kind=WardKind.WARD, is_active=True)
    db_session.add(other_ward)
    db_session.flush()

    bad_ward = client.post(
        f"/api/v1/admin/account-requests/{user.id}/approve",
        json={"ward_id": "00000000-0000-0000-0000-000000000000"},
        headers=headers,
    )
    assert bad_ward.status_code == 422

    response = client.post(
        f"/api/v1/admin/account-requests/{user.id}/approve",
        json={"role": "doctor", "ward_id": str(other_ward.id)},
        headers=headers,
    )
    assert response.status_code == 200
    assert response.json()["ward"] == "Override Ward"


def test_account_request_not_found(client, db_session):
    headers = _admin_headers(client, db_session)
    response = client.get(
        "/api/v1/admin/account-requests/00000000-0000-0000-0000-000000000000", headers=headers
    )
    assert response.status_code == 404


def test_recent_decisions_lists_approved_and_rejected(client, outbox, ward, db_session):
    headers = _admin_headers(client, db_session)
    _register_pending_doctor(client, outbox, ward, "recentapprove@example.com")
    user = db_session.query(User).filter(User.email == "recentapprove@example.com").one()
    client.post(f"/api/v1/admin/account-requests/{user.id}/approve", json={}, headers=headers)

    response = client.get("/api/v1/admin/account-requests/recent-decisions?hours=24", headers=headers)
    assert response.status_code == 200
    assert any(item["id"] == str(user.id) and item["decision"] == "approved" for item in response.json())


def test_admin_list_and_update_users(client, outbox, db_session):
    headers = _admin_headers(client, db_session)
    other = User(
        full_name="Someone Else",
        email="someone-else@example.com",
        mobile_number=unique_mobile(),
        password_hash=hash_password(STRONG_PASSWORD),
        role=UserRole.PATIENT,
        status=UserStatus.ACTIVE,
    )
    db_session.add(other)
    db_session.flush()

    response = client.get("/api/v1/admin/users?q=someone-else", headers=headers)
    assert response.status_code == 200
    assert any(u["email"] == "someone-else@example.com" for u in response.json())

    update = client.patch(
        f"/api/v1/admin/users/{other.id}", json={"status": "suspended"}, headers=headers
    )
    assert update.status_code == 200
    assert update.json()["status"] == "suspended"


def test_admin_list_users_filters_and_validation(client, db_session):
    headers = _admin_headers(client, db_session)

    by_role = client.get("/api/v1/admin/users?role=admin", headers=headers)
    assert by_role.status_code == 200

    bad_role = client.get("/api/v1/admin/users?role=not-a-role", headers=headers)
    assert bad_role.status_code == 422
    assert bad_role.json()["error"]["code"] == "invalid_role"

    bad_status = client.get("/api/v1/admin/users?status=not-a-status", headers=headers)
    assert bad_status.status_code == 422
    assert bad_status.json()["error"]["code"] == "invalid_status"


def test_admin_update_user_not_found(client, db_session):
    headers = _admin_headers(client, db_session)
    response = client.patch(
        "/api/v1/admin/users/00000000-0000-0000-0000-000000000000",
        json={"status": "active"},
        headers=headers,
    )
    assert response.status_code == 404


def test_admin_update_user_invalid_role_status_ward(client, outbox, ward, db_session):
    headers = _admin_headers(client, db_session)
    client.post(
        "/api/v1/auth/register", json=doctor_payload("wardupdate@example.com", unique_mobile(), str(ward.id))
    )
    code = code_sent_to(outbox, "wardupdate@example.com")
    client.post("/api/v1/auth/verify-email", json={"email": "wardupdate@example.com", "code": code})
    doctor = db_session.query(User).filter(User.email == "wardupdate@example.com").one()

    bad_role = client.patch(f"/api/v1/admin/users/{doctor.id}", json={"role": "nope"}, headers=headers)
    assert bad_role.status_code == 422

    bad_status = client.patch(
        f"/api/v1/admin/users/{doctor.id}", json={"status": "nope"}, headers=headers
    )
    assert bad_status.status_code == 422

    import uuid as uuid_module

    bad_ward = client.patch(
        f"/api/v1/admin/users/{doctor.id}", json={"ward_id": str(uuid_module.uuid4())}, headers=headers
    )
    assert bad_ward.status_code == 422

    from app.modules.m08_dashboard.models.ward import Ward, WardKind

    other_ward = Ward(name="Another Ward X", code="OW", kind=WardKind.WARD, is_active=True)
    db_session.add(other_ward)
    db_session.flush()
    good_ward = client.patch(
        f"/api/v1/admin/users/{doctor.id}", json={"ward_id": str(other_ward.id)}, headers=headers
    )
    assert good_ward.status_code == 200
    assert good_ward.json()["ward"] == "Another Ward X"


def test_admin_cannot_suspend_or_demote_self(client, db_session):
    admin = _make_admin(db_session, "selfcheck@example.com")
    login = client.post(
        "/api/v1/auth/login", json={"email": "selfcheck@example.com", "password": STRONG_PASSWORD}
    ).json()
    headers = {"Authorization": f"Bearer {login['access_token']}"}

    response = client.patch(
        f"/api/v1/admin/users/{admin.id}", json={"status": "suspended"}, headers=headers
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "cannot_modify_self"

    demote = client.patch(f"/api/v1/admin/users/{admin.id}", json={"role": "doctor"}, headers=headers)
    assert demote.status_code == 400


def test_admin_delete_user_removes_account(client, outbox, ward, db_session):
    headers = _admin_headers(client, db_session)
    _register_pending_doctor(client, outbox, ward, "deleteme@example.com", pmdc="77777-P")
    user = db_session.query(User).filter(User.email == "deleteme@example.com").one()
    user_id = user.id

    response = client.delete(f"/api/v1/admin/users/{user_id}", headers=headers)
    assert response.status_code == 204

    assert db_session.get(User, user_id) is None
    assert db_session.query(StaffProfile).filter(StaffProfile.user_id == user_id).first() is None

    audit_rows = db_session.query(AuditLog).filter(AuditLog.action == "admin.user_deleted").all()
    assert any(str(row.entity_id) == str(user_id) for row in audit_rows)

    login = client.post(
        "/api/v1/auth/login", json={"email": "deleteme@example.com", "password": STRONG_PASSWORD}
    )
    assert login.status_code == 401


def test_admin_delete_user_not_found(client, db_session):
    headers = _admin_headers(client, db_session)
    response = client.delete(
        "/api/v1/admin/users/00000000-0000-0000-0000-000000000000", headers=headers
    )
    assert response.status_code == 404


def test_admin_cannot_delete_self(client, db_session):
    admin = _make_admin(db_session, "deleteself@example.com")
    login = client.post(
        "/api/v1/auth/login", json={"email": "deleteself@example.com", "password": STRONG_PASSWORD}
    ).json()
    headers = {"Authorization": f"Bearer {login['access_token']}"}

    response = client.delete(f"/api/v1/admin/users/{admin.id}", headers=headers)
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "cannot_delete_self"
    assert db_session.get(User, admin.id) is not None


def test_admin_delete_user_nulls_references_on_other_records(client, outbox, ward, db_session):
    headers = _admin_headers(client, db_session)

    # Reviewer doctor approves a second doctor's application, then gets deleted.
    _register_pending_doctor(client, outbox, ward, "reviewer@example.com", pmdc="88881-P")
    reviewer = db_session.query(User).filter(User.email == "reviewer@example.com").one()
    client.post(f"/api/v1/admin/account-requests/{reviewer.id}/approve", json={}, headers=headers)
    db_session.refresh(reviewer)

    _register_pending_doctor(client, outbox, ward, "reviewed@example.com", pmdc="88882-P")
    reviewed = db_session.query(User).filter(User.email == "reviewed@example.com").one()
    reviewed_profile = db_session.query(StaffProfile).filter(StaffProfile.user_id == reviewed.id).one()
    reviewed_profile.reviewed_by = reviewer.id
    db_session.flush()
    reviewed_profile_id = reviewed_profile.id

    response = client.delete(f"/api/v1/admin/users/{reviewer.id}", headers=headers)
    assert response.status_code == 204

    db_session.expire_all()
    surviving_profile = db_session.get(StaffProfile, reviewed_profile_id)
    assert surviving_profile is not None
    assert surviving_profile.reviewed_by is None


def test_licence_not_found_label_for_bad_staff_id(client, outbox, ward, db_session):
    headers = _admin_headers(client, db_session)
    client.post(
        "/api/v1/auth/register",
        json=nurse_payload("badlicence@example.com", unique_mobile(), str(ward.id), staff_id="N-9999"),
    )
    code = code_sent_to(outbox, "badlicence@example.com")
    client.post("/api/v1/auth/verify-email", json={"email": "badlicence@example.com", "code": code})

    user = db_session.query(User).filter(User.email == "badlicence@example.com").one()
    staff_profile = db_session.query(StaffProfile).filter(StaffProfile.user_id == user.id).one()
    staff_profile.checks = {**staff_profile.checks, "licence_format": {"passed": False, "detail": "Licence not found"}}
    db_session.flush()

    response = client.get("/api/v1/admin/account-requests?status=waiting&q=badlicence", headers=headers)
    assert response.status_code == 200
    item = next(i for i in response.json()["items"] if i["email"] == "badlicence@example.com")
    assert item["checks_label"] == "Licence not found"
