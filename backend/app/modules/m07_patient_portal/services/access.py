"""Resolves which Patient a portal request is about: "me" (no patient_id
in the URL) or a family member (/portal/patients/{patient_id}/...).
Every portal route is defined once and registered under both paths (two
@router decorators on the same function - see routes/*.py), with
patient_id defaulting to None so FastAPI treats it as a path parameter
on one route and simply absent on the other; this one function is what
tells the two apart.

Belongs to: Module 7 Patient Portal.
"""

import uuid

from sqlalchemy.orm import Session

from app.modules.m08_dashboard.models.patient import Patient
from app.modules.m08_dashboard.services.patients import get_or_create_portal_patient
from app.modules.m09_auth_rbac.models.user import User
from app.modules.m09_auth_rbac.permissions import require_portal_access


def resolve_portal_patient(
    db: Session,
    current_user: User,
    patient_id: uuid.UUID | None,
    *,
    write: bool = False,
) -> Patient:
    if patient_id is None:
        return get_or_create_portal_patient(db, current_user)
    return require_portal_access(write=write)(patient_id=patient_id, current_user=current_user, db=db)
