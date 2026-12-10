"""Shared test helpers: registration payload builders and an "outbox"
that captures what would have been emailed, so tests can read the
plaintext verification code / reset token without it ever being
returned by the API (it's stored hashed - see security.hash_token).

Belongs to: shared infrastructure (tests), used by every module's tests.
"""

from urllib.parse import parse_qs, urlparse

STRONG_PASSWORD = "Str0ng!Pass"

_EMAIL_FUNCTIONS = (
    "send_verification_code_email",
    "send_account_under_review_email",
    "send_approved_email",
    "send_rejected_email",
    "send_needs_info_email",
    "send_reset_link_email",
    "send_password_changed_email",
)


def patch_outbox(monkeypatch):
    """Monkeypatch every send_*_email function where routes imported it,
    recording calls into the returned list instead of actually sending."""
    import app.modules.m09_auth_rbac.routes.auth as auth_routes
    import app.modules.m09_auth_rbac.routes.users as users_routes
    import app.modules.m10_admin.routes.account_requests as account_request_routes

    sent: list[dict] = []

    def _recorder(name):
        def _fn(*args, **kwargs):
            sent.append({"fn": name, "args": args, "kwargs": kwargs})

        return _fn

    for module in (auth_routes, users_routes, account_request_routes):
        for fn_name in _EMAIL_FUNCTIONS:
            if hasattr(module, fn_name):
                monkeypatch.setattr(module, fn_name, _recorder(fn_name))
    return sent


def last_call(outbox: list[dict], fn_name: str, email: str) -> dict | None:
    for entry in reversed(outbox):
        if entry["fn"] == fn_name and entry["args"] and entry["args"][0] == email:
            return entry
    return None


def code_sent_to(outbox: list[dict], email: str) -> str:
    entry = last_call(outbox, "send_verification_code_email", email)
    assert entry is not None, f"no verification code was sent to {email}"
    return entry["args"][2]


def reset_token_sent_to(outbox: list[dict], email: str) -> str:
    entry = last_call(outbox, "send_reset_link_email", email)
    assert entry is not None, f"no reset link was sent to {email}"
    reset_url = entry["args"][2]
    query = parse_qs(urlparse(reset_url).query)
    return query["token"][0]


def patient_payload(email: str, mobile: str, **overrides) -> dict:
    payload = {
        "role": "patient",
        "full_name": "Ali Raza",
        "email": email,
        "mobile_number": mobile,
        "date_of_birth": "1990-05-12",
        "gender": "male",
        "password": STRONG_PASSWORD,
        "confirm_password": STRONG_PASSWORD,
        "accepted_disclaimer": True,
    }
    payload.update(overrides)
    return payload


def doctor_payload(email: str, mobile: str, department_id: str, pmdc: str = "12345-P", **overrides) -> dict:
    payload = {
        "role": "doctor",
        "full_name": "Dr. Test Doctor",
        "email": email,
        "mobile_number": mobile,
        "pmdc_number": pmdc,
        "department_id": department_id,
        "password": STRONG_PASSWORD,
        "confirm_password": STRONG_PASSWORD,
        "accepted_terms": True,
    }
    payload.update(overrides)
    return payload


def nurse_payload(email: str, mobile: str, ward_id: str, staff_id: str = "N-2290", **overrides) -> dict:
    payload = {
        "role": "nurse",
        "full_name": "Nurse Test Nurse",
        "email": email,
        "mobile_number": mobile,
        "staff_id": staff_id,
        "ward_id": ward_id,
        "password": STRONG_PASSWORD,
        "confirm_password": STRONG_PASSWORD,
        "accepted_terms": True,
    }
    payload.update(overrides)
    return payload


_mobile_counter = {"n": 0}


def unique_mobile() -> str:
    _mobile_counter["n"] += 1
    return f"+92300999{_mobile_counter['n']:04d}"
