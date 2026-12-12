"""Server-side role checks used as FastAPI dependencies, e.g.
require_role("doctor"), so nurses/patients cannot call doctor-only
endpoints even if the UI is bypassed. Imported by every other module's
routes.

Belongs to: Module 9 Login & Role-Based Access.
"""

import uuid
from collections.abc import Callable

from fastapi import Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_active_user
from app.core.errors import AppError
from app.db.session import get_db
from app.modules.m09_auth_rbac.models.enums import UserRole
from app.modules.m09_auth_rbac.models.user import User

# The single source of truth for "what can this role do", reused both to
# enforce access (require_permission) and to show the admin "What this
# account can do" list on the account-review screen (Figma 33).
ROLE_PERMISSIONS: dict[UserRole, list[str]] = {
    UserRole.DOCTOR: [
        "view_ward_patients",
        "act_on_alerts",
        "approve_treatment_plans",
        "approve_medicine_changes",
        "use_ai_assistant",
    ],
    UserRole.NURSE: [
        "view_ward_patients",
        "record_vitals",
        "acknowledge_alerts",
        "escalate_alerts",
        "complete_tasks",
    ],
    UserRole.PATIENT: [
        "view_own_record",
        "manage_own_medicines",
        "use_ai_assistant",
    ],
    UserRole.ADMIN: [
        "manage_accounts",
        "manage_settings",
        "view_audit_log",
    ],
}


def permissions_for_role(role: UserRole | str) -> list[str]:
    role_enum = role if isinstance(role, UserRole) else UserRole(role)
    return ROLE_PERMISSIONS.get(role_enum, [])


def require_role(*allowed_roles: UserRole | str) -> Callable:
    """Return a FastAPI dependency that only allows the given roles through."""
    allowed = {r.value if isinstance(r, UserRole) else r for r in allowed_roles}

    def _dependency(current_user: User = Depends(get_current_active_user)) -> User:
        if current_user.role.value not in allowed:
            raise AppError(
                code="forbidden",
                message="You do not have permission to perform this action.",
                status_code=403,
            )
        return current_user

    return _dependency


def require_patient_access(
    patient_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """FastAPI dependency (binds to a path parameter literally named
    `patient_id`) that loads and returns the Patient, or raises before any
    route body runs: doctor/nurse -> patients in their own ward
    (staff_profiles.ward_id) or where they are the attending doctor;
    patient -> only the patient record linked to their own user account;
    admin -> never (clinical data is out of scope for that role). Module 8's
    explicit nurse/doctor assignments (m08_dashboard.models.assignment)
    also grant access.

    Imports Patient from m08_dashboard locally (not at module load time)
    to avoid a import-time cycle: m08_dashboard's Patient model only
    type-checks against m09_auth_rbac.User, so importing Patient here is
    one-directional and safe at call time, but importing it at the top of
    this module would make m09 and m08 depend on each other eagerly.
    """
    from app.modules.m08_dashboard.models.patient import Patient

    patient = db.get(Patient, patient_id)
    if patient is None:
        raise AppError("not_found", "Patient not found.", 404)

    if current_user.role == UserRole.PATIENT:
        if patient.user_id == current_user.id:
            return patient
        raise AppError("forbidden", "You do not have permission to perform this action.", 403)

    if current_user.role in (UserRole.DOCTOR, UserRole.NURSE):
        staff_profile = current_user.staff_profile
        same_ward = staff_profile is not None and staff_profile.ward_id == patient.ward_id
        is_attending = patient.attending_doctor_id == current_user.id
        if same_ward or is_attending:
            return patient
        # Module 8: an explicit assignment (e.g. a nurse covering another
        # ward) also grants access.
        from app.modules.m08_dashboard.models.assignment import Assignment

        assigned = (
            db.query(Assignment.id)
            .filter(
                Assignment.patient_id == patient.id,
                Assignment.user_id == current_user.id,
                Assignment.unassigned_at.is_(None),
            )
            .first()
        )
        if assigned is not None:
            return patient
        raise AppError("forbidden", "You do not have permission to perform this action.", 403)

    # Admins manage accounts/settings, never clinical data.
    raise AppError("forbidden", "You do not have permission to perform this action.", 403)


def check_portal_access(db: Session, current_user: User, patient, *, write: bool = False) -> None:
    """The actual rule behind require_portal_access, pulled out as a plain
    function so a resource-id endpoint (a medicine/scan/warning/reminder
    already loaded by its own id) can check access against the Patient it
    belongs to, without needing patient_id in the URL too: a patient user
    can always act on their own portal Patient; they can read (never
    write) any Patient they hold an ACTIVE family_links row for; and they
    can also write for a dependent specifically (a Patient with no
    user_id of their own - a child added via POST /portal/family/dependents),
    since nobody else can act for one. Doctors/nurses/admins get 403 here
    - Module 8 is where staff see medicines clinically. Raises AppError;
    returns nothing on success.
    """
    from app.modules.m07_patient_portal.models.family_link import FamilyLink, FamilyLinkStatus

    if current_user.role != UserRole.PATIENT:
        raise AppError("forbidden", "You do not have permission to perform this action.", 403)

    if patient.user_id == current_user.id:
        return

    link = (
        db.query(FamilyLink)
        .filter(
            FamilyLink.owner_user_id == current_user.id,
            FamilyLink.patient_id == patient.id,
            FamilyLink.status == FamilyLinkStatus.ACTIVE,
        )
        .one_or_none()
    )
    if link is None:
        raise AppError("forbidden", "You do not have permission to perform this action.", 403)
    if not write:
        return
    if patient.user_id is not None:
        raise AppError(
            "forbidden",
            "Only they can change their own medicines - you can view them, but not edit them.",
            403,
        )


def require_portal_access(write: bool = False) -> Callable:
    """Return a FastAPI dependency (binds to a path parameter literally
    named `patient_id`) applying check_portal_access for an endpoint
    whose URL names the patient directly (GET /portal/patients/{patient_id}/...).

    write=True is for endpoints that change a family member's medicines
    or mark their doses; write=False (the default) is for every
    read-only family view.
    """

    def _dependency(
        patient_id: uuid.UUID,
        current_user: User = Depends(get_current_active_user),
        db: Session = Depends(get_db),
    ):
        from app.modules.m08_dashboard.models.patient import Patient

        patient = db.get(Patient, patient_id)
        if patient is None:
            raise AppError("not_found", "Patient not found.", 404)
        check_portal_access(db, current_user, patient, write=write)
        return patient

    return _dependency


def require_permission(permission: str) -> Callable:
    """Return a FastAPI dependency that only allows roles granted `permission`."""

    def _dependency(current_user: User = Depends(get_current_active_user)) -> User:
        if permission not in permissions_for_role(current_user.role):
            raise AppError(
                code="forbidden",
                message="You do not have permission to perform this action.",
                status_code=403,
            )
        return current_user

    return _dependency
