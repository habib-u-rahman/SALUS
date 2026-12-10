"""Server-side role checks used as FastAPI dependencies, e.g.
require_role("doctor"), so nurses/patients cannot call doctor-only
endpoints even if the UI is bypassed. Imported by every other module's
routes.

Belongs to: Module 9 Login & Role-Based Access.
"""

from collections.abc import Callable

from fastapi import Depends

from app.api.deps import get_current_active_user
from app.core.errors import AppError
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
