"""Tests for registration, email verification, login, token refresh, and
forgot/reset password - Figma screens 01-08.

Belongs to: Module 9 Login & Role-Based Access.
"""

from datetime import UTC, datetime, timedelta

from app.modules.m09_auth_rbac.models.email_code import EmailCode
from app.modules.m09_auth_rbac.models.refresh_token import RefreshToken
from app.modules.m09_auth_rbac.models.user import User
from tests.helpers import (
    STRONG_PASSWORD,
    code_sent_to,
    doctor_payload,
    nurse_payload,
    patient_payload,
    reset_token_sent_to,
    unique_mobile,
)

# ---------------------------------------------------------------------------
# Registration
# ---------------------------------------------------------------------------


def test_register_patient_success(client, outbox):
    payload = patient_payload("patient1@example.com", unique_mobile())
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "pending_verification"
    assert code_sent_to(outbox, "patient1@example.com")


def test_register_doctor_success(client, outbox, ward):
    payload = doctor_payload("doctor1@example.com", unique_mobile(), str(ward.id))
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 201
    assert response.json()["status"] == "pending_verification"


def test_register_nurse_success(client, outbox, ward):
    payload = nurse_payload("nurse1@example.com", unique_mobile(), str(ward.id))
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 201


def test_register_rejects_admin_role(client):
    payload = patient_payload("admin-try@example.com", unique_mobile())
    payload["role"] = "admin"
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 422


def test_register_duplicate_email(client, outbox):
    payload = patient_payload("dupe@example.com", unique_mobile())
    assert client.post("/api/v1/auth/register", json=payload).status_code == 201
    payload2 = patient_payload("dupe@example.com", unique_mobile())
    response = client.post("/api/v1/auth/register", json=payload2)
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "email_taken"


def test_register_duplicate_mobile(client, outbox):
    mobile = unique_mobile()
    assert client.post("/api/v1/auth/register", json=patient_payload("a@example.com", mobile)).status_code == 201
    response = client.post("/api/v1/auth/register", json=patient_payload("b@example.com", mobile))
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "mobile_taken"


def test_register_invalid_full_name(client):
    payload = patient_payload("badname@example.com", unique_mobile(), full_name="X1")
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 422
    assert "full_name" in response.json()["error"]["fields"]


def test_register_weak_password(client):
    # a letters-only password has no number and no symbol
    payload = patient_payload(
        "weak@example.com", unique_mobile(), password="alllowercase", confirm_password="alllowercase"
    )
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 422


def test_register_password_mismatch(client):
    payload = patient_payload("mismatch@example.com", unique_mobile())
    payload["confirm_password"] = "Different1!"
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 422


def test_register_password_contains_email(client):
    payload = patient_payload("secretuser@example.com", unique_mobile())
    payload["password"] = "secretuser1!"
    payload["confirm_password"] = "secretuser1!"
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 422


def test_register_invalid_pmdc_format(client, ward):
    payload = doctor_payload("baddoc@example.com", unique_mobile(), str(ward.id), pmdc="not-a-number")
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 422


def test_register_invalid_staff_id_format(client, ward):
    payload = nurse_payload("badnurse@example.com", unique_mobile(), str(ward.id), staff_id="12345")
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 422


def test_register_future_date_of_birth(client):
    payload = patient_payload("future@example.com", unique_mobile(), date_of_birth="2999-01-01")
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 422


def test_register_must_accept_disclaimer(client):
    payload = patient_payload("nodisclaimer@example.com", unique_mobile(), accepted_disclaimer=False)
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 422


def test_register_must_accept_terms(client, ward):
    payload = doctor_payload("noterms@example.com", unique_mobile(), str(ward.id), accepted_terms=False)
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 422


def test_register_invalid_ward(client):
    import uuid as uuid_module

    payload = doctor_payload("badward@example.com", unique_mobile(), str(uuid_module.uuid4()))
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "invalid_ward"


# ---------------------------------------------------------------------------
# Email verification
# ---------------------------------------------------------------------------


def test_verify_email_patient_auto_login(client, outbox):
    client.post("/api/v1/auth/register", json=patient_payload("verify-patient@example.com", unique_mobile()))
    code = code_sent_to(outbox, "verify-patient@example.com")

    response = client.post(
        "/api/v1/auth/verify-email", json={"email": "verify-patient@example.com", "code": code}
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "active"
    assert body["access_token"]
    assert body["user"]["role"] == "patient"


def test_verify_email_doctor_pending_approval_with_checks(client, outbox, ward):
    client.post(
        "/api/v1/auth/register",
        json=doctor_payload("verify-doctor@example.com", unique_mobile(), str(ward.id)),
    )
    code = code_sent_to(outbox, "verify-doctor@example.com")

    response = client.post(
        "/api/v1/auth/verify-email", json={"email": "verify-doctor@example.com", "code": code}
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "pending_approval"
    assert body["next"] == "account_under_review"
    assert "access_token" not in body or body["access_token"] is None


def test_verify_email_wrong_code_then_locked_after_max_attempts(client, outbox):
    client.post("/api/v1/auth/register", json=patient_payload("wrongcode@example.com", unique_mobile()))

    for _ in range(5):
        response = client.post(
            "/api/v1/auth/verify-email", json={"email": "wrongcode@example.com", "code": "000000"}
        )
        assert response.status_code == 400
        assert response.json()["error"]["code"] == "invalid_code"

    response = client.post(
        "/api/v1/auth/verify-email", json={"email": "wrongcode@example.com", "code": "000000"}
    )
    assert response.json()["error"]["code"] == "code_locked"


def test_verify_email_unknown_user_is_invalid_code(client):
    response = client.post(
        "/api/v1/auth/verify-email", json={"email": "doesnotexist@example.com", "code": "123456"}
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "invalid_code"


def test_verify_email_expired_code(client, outbox, db_session):
    client.post("/api/v1/auth/register", json=patient_payload("expired@example.com", unique_mobile()))
    code = code_sent_to(outbox, "expired@example.com")

    user = db_session.query(User).filter(User.email == "expired@example.com").one()
    email_code = (
        db_session.query(EmailCode).filter(EmailCode.user_id == user.id).order_by(EmailCode.created_at.desc()).first()
    )
    email_code.expires_at = datetime.now(UTC) - timedelta(minutes=1)
    db_session.flush()

    response = client.post("/api/v1/auth/verify-email", json={"email": "expired@example.com", "code": code})
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "invalid_code"


def test_resend_code_cooldown(client, outbox):
    client.post("/api/v1/auth/register", json=patient_payload("resend@example.com", unique_mobile()))

    first = client.post("/api/v1/auth/resend-code", json={"email": "resend@example.com"})
    assert first.status_code == 200

    second = client.post("/api/v1/auth/resend-code", json={"email": "resend@example.com"})
    assert second.status_code == 429
    assert second.json()["error"]["code"] == "resend_too_soon"


def test_resend_code_unknown_email_generic_response(client):
    response = client.post("/api/v1/auth/resend-code", json={"email": "nobody@example.com"})
    assert response.status_code == 200


# ---------------------------------------------------------------------------
# Login
# ---------------------------------------------------------------------------


def _register_and_verify_patient(client, outbox, email: str) -> None:
    client.post("/api/v1/auth/register", json=patient_payload(email, unique_mobile()))
    code = code_sent_to(outbox, email)
    client.post("/api/v1/auth/verify-email", json={"email": email, "code": code})


def test_login_success_active_user(client, outbox):
    _register_and_verify_patient(client, outbox, "login-ok@example.com")
    response = client.post(
        "/api/v1/auth/login", json={"email": "login-ok@example.com", "password": STRONG_PASSWORD}
    )
    assert response.status_code == 200
    body = response.json()
    assert body["access_token"]
    assert body["refresh_token"]
    assert body["user"]["email"] == "login-ok@example.com"


def test_login_wrong_password_increments_failed_count(client, outbox, db_session):
    _register_and_verify_patient(client, outbox, "login-wrong@example.com")
    response = client.post(
        "/api/v1/auth/login", json={"email": "login-wrong@example.com", "password": "WrongPass1!"}
    )
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "invalid_credentials"
    user = db_session.query(User).filter(User.email == "login-wrong@example.com").one()
    assert user.failed_login_count == 1


def test_login_locks_after_max_failed_attempts(client, outbox):
    _register_and_verify_patient(client, outbox, "login-lock@example.com")
    for _ in range(5):
        client.post("/api/v1/auth/login", json={"email": "login-lock@example.com", "password": "WrongPass1!"})

    response = client.post(
        "/api/v1/auth/login", json={"email": "login-lock@example.com", "password": "WrongPass1!"}
    )
    assert response.status_code == 423
    assert response.json()["error"]["code"] == "account_locked"
    assert response.json()["error"]["minutes_left"] > 0

    # even the correct password is rejected while locked
    response = client.post(
        "/api/v1/auth/login", json={"email": "login-lock@example.com", "password": STRONG_PASSWORD}
    )
    assert response.status_code == 423


def test_login_pending_verification_sends_fresh_code(client, outbox):
    client.post("/api/v1/auth/register", json=patient_payload("stillpending@example.com", unique_mobile()))
    response = client.post(
        "/api/v1/auth/login", json={"email": "stillpending@example.com", "password": STRONG_PASSWORD}
    )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "email_not_verified"
    assert code_sent_to(outbox, "stillpending@example.com")


def test_login_pending_approval(client, outbox, ward):
    client.post("/api/v1/auth/register", json=doctor_payload("pendingdoc@example.com", unique_mobile(), str(ward.id)))
    code = code_sent_to(outbox, "pendingdoc@example.com")
    client.post("/api/v1/auth/verify-email", json={"email": "pendingdoc@example.com", "code": code})

    response = client.post(
        "/api/v1/auth/login", json={"email": "pendingdoc@example.com", "password": STRONG_PASSWORD}
    )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "account_under_review"


def test_login_needs_info_with_message(client, outbox, ward, db_session):
    from app.modules.m09_auth_rbac.models.enums import UserStatus

    client.post(
        "/api/v1/auth/register", json=doctor_payload("needsinfo@example.com", unique_mobile(), str(ward.id))
    )
    code = code_sent_to(outbox, "needsinfo@example.com")
    client.post("/api/v1/auth/verify-email", json={"email": "needsinfo@example.com", "code": code})

    user = db_session.query(User).filter(User.email == "needsinfo@example.com").one()
    user.status = UserStatus.NEEDS_INFO
    user.staff_profile.info_request_message = "Please upload your PMDC certificate."
    db_session.flush()

    response = client.post(
        "/api/v1/auth/login", json={"email": "needsinfo@example.com", "password": STRONG_PASSWORD}
    )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "account_needs_info"
    assert "PMDC certificate" in response.json()["error"]["message"]


def test_login_rejected_status(client, outbox, ward, db_session):
    from app.modules.m09_auth_rbac.models.enums import UserStatus

    client.post("/api/v1/auth/register", json=doctor_payload("rejecteddoc@example.com", unique_mobile(), str(ward.id)))
    code = code_sent_to(outbox, "rejecteddoc@example.com")
    client.post("/api/v1/auth/verify-email", json={"email": "rejecteddoc@example.com", "code": code})

    user = db_session.query(User).filter(User.email == "rejecteddoc@example.com").one()
    user.status = UserStatus.REJECTED
    user.staff_profile.rejection_reason = "Licence could not be confirmed."
    db_session.flush()

    response = client.post(
        "/api/v1/auth/login", json={"email": "rejecteddoc@example.com", "password": STRONG_PASSWORD}
    )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "account_rejected"
    assert response.json()["error"]["reason"] == "Licence could not be confirmed."


def test_login_suspended_status(client, outbox, db_session):
    from app.modules.m09_auth_rbac.models.enums import UserStatus

    _register_and_verify_patient(client, outbox, "suspended@example.com")
    user = db_session.query(User).filter(User.email == "suspended@example.com").one()
    user.status = UserStatus.SUSPENDED
    db_session.flush()

    response = client.post(
        "/api/v1/auth/login", json={"email": "suspended@example.com", "password": STRONG_PASSWORD}
    )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "account_suspended"


def test_login_unknown_email(client):
    response = client.post("/api/v1/auth/login", json={"email": "nouser@example.com", "password": "whatever1!"})
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "invalid_credentials"


def test_oauth2_token_endpoint(client, outbox):
    _register_and_verify_patient(client, outbox, "oauth2@example.com")
    response = client.post(
        "/api/v1/auth/token",
        data={"username": "oauth2@example.com", "password": STRONG_PASSWORD},
    )
    assert response.status_code == 200
    assert response.json()["access_token"]


# ---------------------------------------------------------------------------
# Token refresh / logout
# ---------------------------------------------------------------------------


def test_refresh_rotates_tokens(client, outbox):
    _register_and_verify_patient(client, outbox, "refresh@example.com")
    login = client.post(
        "/api/v1/auth/login", json={"email": "refresh@example.com", "password": STRONG_PASSWORD}
    ).json()

    response = client.post("/api/v1/auth/refresh", json={"refresh_token": login["refresh_token"]})
    assert response.status_code == 200
    new_tokens = response.json()
    assert new_tokens["refresh_token"] != login["refresh_token"]


def test_refresh_reuse_detected_revokes_all(client, outbox, db_session):
    _register_and_verify_patient(client, outbox, "reuse@example.com")
    login = client.post(
        "/api/v1/auth/login", json={"email": "reuse@example.com", "password": STRONG_PASSWORD}
    ).json()
    old_refresh = login["refresh_token"]

    first_refresh = client.post("/api/v1/auth/refresh", json={"refresh_token": old_refresh})
    assert first_refresh.status_code == 200
    new_refresh = first_refresh.json()["refresh_token"]

    # Reusing the OLD (already rotated) token is treated as theft.
    reuse_attempt = client.post("/api/v1/auth/refresh", json={"refresh_token": old_refresh})
    assert reuse_attempt.status_code == 401

    # The new token (issued by the legitimate rotation) must now be dead too.
    second_attempt = client.post("/api/v1/auth/refresh", json={"refresh_token": new_refresh})
    assert second_attempt.status_code == 401

    user = db_session.query(User).filter(User.email == "reuse@example.com").one()
    remaining = (
        db_session.query(RefreshToken)
        .filter(RefreshToken.user_id == user.id, RefreshToken.revoked_at.is_(None))
        .count()
    )
    assert remaining == 0


def test_refresh_unknown_token(client):
    response = client.post("/api/v1/auth/refresh", json={"refresh_token": "not-a-real-token"})
    assert response.status_code == 401


def test_logout_revokes_token(client, outbox, db_session):
    _register_and_verify_patient(client, outbox, "logout@example.com")
    login = client.post(
        "/api/v1/auth/login", json={"email": "logout@example.com", "password": STRONG_PASSWORD}
    ).json()

    response = client.post("/api/v1/auth/logout", json={"refresh_token": login["refresh_token"]})
    assert response.status_code == 200

    retry = client.post("/api/v1/auth/refresh", json={"refresh_token": login["refresh_token"]})
    assert retry.status_code == 401


def test_logout_all_revokes_everything(client, outbox):
    _register_and_verify_patient(client, outbox, "logoutall@example.com")
    login = client.post(
        "/api/v1/auth/login", json={"email": "logoutall@example.com", "password": STRONG_PASSWORD}
    ).json()

    response = client.post(
        "/api/v1/auth/logout-all",
        headers={"Authorization": f"Bearer {login['access_token']}"},
    )
    assert response.status_code == 200

    retry = client.post("/api/v1/auth/refresh", json={"refresh_token": login["refresh_token"]})
    assert retry.status_code == 401


# ---------------------------------------------------------------------------
# Forgot / reset password
# ---------------------------------------------------------------------------


def test_forgot_password_sends_link_for_existing_user(client, outbox):
    _register_and_verify_patient(client, outbox, "forgot@example.com")
    response = client.post("/api/v1/auth/forgot-password", json={"email": "forgot@example.com"})
    assert response.status_code == 200
    assert reset_token_sent_to(outbox, "forgot@example.com")


def test_forgot_password_generic_for_unknown_email(client, outbox):
    response = client.post("/api/v1/auth/forgot-password", json={"email": "unknown@example.com"})
    assert response.status_code == 200


def test_reset_password_success_revokes_sessions(client, outbox):
    _register_and_verify_patient(client, outbox, "reset@example.com")
    login = client.post(
        "/api/v1/auth/login", json={"email": "reset@example.com", "password": STRONG_PASSWORD}
    ).json()

    client.post("/api/v1/auth/forgot-password", json={"email": "reset@example.com"})
    token = reset_token_sent_to(outbox, "reset@example.com")

    response = client.post(
        "/api/v1/auth/reset-password",
        json={"token": token, "new_password": "NewStr0ng!Pass", "confirm_new_password": "NewStr0ng!Pass"},
    )
    assert response.status_code == 200

    # old refresh token should be dead now
    retry = client.post("/api/v1/auth/refresh", json={"refresh_token": login["refresh_token"]})
    assert retry.status_code == 401

    # new password works
    relogin = client.post(
        "/api/v1/auth/login", json={"email": "reset@example.com", "password": "NewStr0ng!Pass"}
    )
    assert relogin.status_code == 200


def test_reset_password_rejects_same_as_old(client, outbox):
    _register_and_verify_patient(client, outbox, "sameold@example.com")
    client.post("/api/v1/auth/forgot-password", json={"email": "sameold@example.com"})
    token = reset_token_sent_to(outbox, "sameold@example.com")

    response = client.post(
        "/api/v1/auth/reset-password",
        json={"token": token, "new_password": STRONG_PASSWORD, "confirm_new_password": STRONG_PASSWORD},
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "same_as_old"


def test_reset_password_invalid_token(client):
    response = client.post(
        "/api/v1/auth/reset-password",
        json={
            "token": "not-a-real-token",
            "new_password": "NewStr0ng!Pass",
            "confirm_new_password": "NewStr0ng!Pass",
        },
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "invalid_or_expired"


def test_reset_password_token_single_use(client, outbox):
    _register_and_verify_patient(client, outbox, "singleuse@example.com")
    client.post("/api/v1/auth/forgot-password", json={"email": "singleuse@example.com"})
    token = reset_token_sent_to(outbox, "singleuse@example.com")

    first = client.post(
        "/api/v1/auth/reset-password",
        json={"token": token, "new_password": "NewStr0ng!Pass", "confirm_new_password": "NewStr0ng!Pass"},
    )
    assert first.status_code == 200

    second = client.post(
        "/api/v1/auth/reset-password",
        json={"token": token, "new_password": "AnotherStr0ng!Pass", "confirm_new_password": "AnotherStr0ng!Pass"},
    )
    assert second.status_code == 400


def test_reset_password_validate_token(client, outbox):
    _register_and_verify_patient(client, outbox, "validate@example.com")
    client.post("/api/v1/auth/forgot-password", json={"email": "validate@example.com"})
    token = reset_token_sent_to(outbox, "validate@example.com")

    ok = client.get(f"/api/v1/auth/reset-password/validate?token={token}")
    assert ok.status_code == 200

    bad = client.get("/api/v1/auth/reset-password/validate?token=garbage")
    assert bad.status_code == 400


def test_auth_options_lists_active_wards(client, ward):
    response = client.get("/api/v1/auth/options")
    assert response.status_code == 200
    body = response.json()
    assert "male" in body["genders"]
    assert any(w["id"] == str(ward.id) for w in body["wards"])


# ---------------------------------------------------------------------------
# Current-user profile (/users/me)
# ---------------------------------------------------------------------------


def _login_headers(client, outbox, email: str) -> dict[str, str]:
    _register_and_verify_patient(client, outbox, email)
    login = client.post("/api/v1/auth/login", json={"email": email, "password": STRONG_PASSWORD}).json()
    return {"Authorization": f"Bearer {login['access_token']}"}


def test_get_me_returns_profile(client, outbox):
    headers = _login_headers(client, outbox, "me1@example.com")
    response = client.get("/api/v1/users/me", headers=headers)
    assert response.status_code == 200
    assert response.json()["email"] == "me1@example.com"


def test_update_me_changes_name_and_mobile(client, outbox):
    headers = _login_headers(client, outbox, "me2@example.com")
    new_mobile = unique_mobile()
    response = client.patch(
        "/api/v1/users/me", json={"full_name": "New Name", "mobile_number": new_mobile}, headers=headers
    )
    assert response.status_code == 200
    body = response.json()
    assert body["full_name"] == "New Name"
    assert body["mobile_number"] == new_mobile


def test_update_me_duplicate_mobile_rejected(client, outbox):
    taken_mobile = unique_mobile()
    _register_and_verify_patient(client, outbox, "other-owner@example.com")
    client.post(
        "/api/v1/auth/register",
        json=patient_payload("mobile-owner@example.com", taken_mobile, accepted_disclaimer=True),
    )

    headers = _login_headers(client, outbox, "me3@example.com")
    response = client.patch("/api/v1/users/me", json={"mobile_number": taken_mobile}, headers=headers)
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "mobile_taken"


def test_change_password_success_revokes_sessions(client, outbox):
    headers = _login_headers(client, outbox, "changepw@example.com")
    login = client.post(
        "/api/v1/auth/login", json={"email": "changepw@example.com", "password": STRONG_PASSWORD}
    ).json()

    response = client.post(
        "/api/v1/users/me/change-password",
        json={
            "current_password": STRONG_PASSWORD,
            "new_password": "BrandNew1!Pass",
            "confirm_new_password": "BrandNew1!Pass",
        },
        headers=headers,
    )
    assert response.status_code == 200

    retry = client.post("/api/v1/auth/refresh", json={"refresh_token": login["refresh_token"]})
    assert retry.status_code == 401

    relogin = client.post(
        "/api/v1/auth/login", json={"email": "changepw@example.com", "password": "BrandNew1!Pass"}
    )
    assert relogin.status_code == 200


def test_change_password_wrong_current_password(client, outbox):
    headers = _login_headers(client, outbox, "changepwwrong@example.com")
    response = client.post(
        "/api/v1/users/me/change-password",
        json={
            "current_password": "NotTheRealOne1!",
            "new_password": "BrandNew1!Pass",
            "confirm_new_password": "BrandNew1!Pass",
        },
        headers=headers,
    )
    assert response.status_code == 401
