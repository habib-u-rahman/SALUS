"""Patient portal home screen (Figma 09).

Belongs to: Module 7 Patient Portal.
"""

import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.modules.m07_patient_portal.schemas.home import HomeOut
from app.modules.m07_patient_portal.services.access import resolve_portal_patient
from app.modules.m07_patient_portal.services.home import build_home
from app.modules.m09_auth_rbac.models.enums import UserRole
from app.modules.m09_auth_rbac.models.user import User
from app.modules.m09_auth_rbac.permissions import require_role

router = APIRouter(prefix="/portal", tags=["portal"])


@router.get("/home", response_model=HomeOut)
@router.get("/patients/{patient_id}/home", response_model=HomeOut)
def get_home(
    patient_id: uuid.UUID | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.PATIENT)),
) -> HomeOut:
    patient = resolve_portal_patient(db, current_user, patient_id)
    return HomeOut(**build_home(db, patient, datetime.now(UTC)))
