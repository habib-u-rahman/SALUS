"""Composes the automatic-checks snapshot shown on the admin "Account
requests" screens (Figma 32/33) for a newly-verified doctor/nurse: email
verified, licence format valid, hospital email domain, no duplicate
licence number. Run once at email-verification time (routes/auth.py
verify_email) and stored on staff_profiles.checks.

Belongs to: Module 9 Login & Role-Based Access.
"""

from datetime import datetime

from sqlalchemy.orm import Session

from app.modules.m09_auth_rbac.models.enums import LicenceType
from app.modules.m09_auth_rbac.models.staff_profile import StaffProfile
from app.modules.m09_auth_rbac.models.user import User
from app.modules.m09_auth_rbac.services.licence_check import check_licence, licence_check_detail
from app.modules.m10_admin.services.settings_service import get_hospital_email_domains


def compute_checks(
    db: Session,
    *,
    email: str,
    licence_type: LicenceType,
    licence_number: str,
    email_verified_at: datetime | None,
    exclude_user_id=None,
) -> dict:
    domain = email.split("@", 1)[-1].lower()
    hospital_domains = {d.lower() for d in get_hospital_email_domains(db)}
    licence_ok = check_licence(licence_type, licence_number)

    duplicate_query = (
        db.query(StaffProfile)
        .join(User, User.id == StaffProfile.user_id)
        .filter(StaffProfile.licence_number == licence_number.strip().upper())
    )
    if exclude_user_id is not None:
        duplicate_query = duplicate_query.filter(StaffProfile.user_id != exclude_user_id)
    duplicate = duplicate_query.first()

    return {
        "email_verified": {
            "passed": email_verified_at is not None,
            "at": email_verified_at.isoformat() if email_verified_at else None,
        },
        "licence_format": {
            "passed": licence_ok,
            "detail": licence_check_detail(licence_type) if licence_ok else "Licence not found",
        },
        "hospital_email_domain": {
            "passed": domain in hospital_domains,
            "domain": domain,
        },
        "no_duplicate": {
            "passed": duplicate is None,
        },
    }


def checks_passed_total(checks: dict) -> tuple[int, int]:
    total = len(checks)
    passed = sum(1 for c in checks.values() if c.get("passed"))
    return passed, total


def checks_label(checks: dict) -> str:
    if not checks.get("licence_format", {}).get("passed", True):
        return "Licence not found"
    passed, total = checks_passed_total(checks)
    return f"{passed} of {total} checks passed"
