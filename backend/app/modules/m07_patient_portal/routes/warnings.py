"""Medicine safety warnings (Figma 09, 13).

Belongs to: Module 7 Patient Portal.
"""

import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.db.session import get_db
from app.modules.m04_riskbridge.models.medication import (
    Medication,
    MedicationWarning,
    WarningStatus,
)
from app.modules.m07_patient_portal.schemas.warning import WarningMedicineRef, WarningOut
from app.modules.m07_patient_portal.services import medicines as medicines_service
from app.modules.m07_patient_portal.services.access import resolve_portal_patient
from app.modules.m08_dashboard.models.patient import Patient
from app.modules.m09_auth_rbac.models.enums import UserRole
from app.modules.m09_auth_rbac.models.user import User
from app.modules.m09_auth_rbac.permissions import check_portal_access, require_role
from app.modules.m10_admin.services.audit import log_action

router = APIRouter(prefix="/portal", tags=["portal-warnings"])


def _medicine_ref(db: Session, medication_id: uuid.UUID | None) -> WarningMedicineRef | None:
    if medication_id is None:
        return None
    medication = db.get(Medication, medication_id)
    if medication is None:
        return None
    return WarningMedicineRef(
        id=medication.id, brand_name=medication.brand_name,
        added_by=medicines_service.prescribed_by_text(medication, db),
    )


def _to_out(db: Session, warning: MedicationWarning) -> WarningOut:
    return WarningOut(
        id=warning.id, patient_id=warning.patient_id, kind=warning.kind.value,
        severity=warning.severity.value, title=warning.title, what_it_means=warning.what_it_means,
        what_you_can_do=warning.what_you_can_do, get_help_if=warning.get_help_if,
        sources=warning.sources, status=warning.status.value, checked_at=warning.checked_at,
        acknowledged_at=warning.acknowledged_at,
        medicine_a=_medicine_ref(db, warning.medication_a_id),
        medicine_b=_medicine_ref(db, warning.medication_b_id),
    )


@router.get("/warnings", response_model=list[WarningOut])
@router.get("/patients/{patient_id}/warnings", response_model=list[WarningOut])
def list_warnings(
    patient_id: uuid.UUID | None = None,
    status: str | None = "open",
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.PATIENT)),
) -> list[WarningOut]:
    patient = resolve_portal_patient(db, current_user, patient_id)
    query = db.query(MedicationWarning).filter(MedicationWarning.patient_id == patient.id)
    if status:
        query = query.filter(MedicationWarning.status == status)
    rows = query.order_by(MedicationWarning.checked_at.desc()).all()
    return [_to_out(db, w) for w in rows]


@router.get("/warnings/{warning_id}", response_model=WarningOut)
def get_warning(
    warning_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.PATIENT)),
) -> WarningOut:
    warning = db.get(MedicationWarning, warning_id)
    if warning is None:
        raise AppError("not_found", "Warning not found.", 404)
    patient = db.get(Patient, warning.patient_id)
    check_portal_access(db, current_user, patient)
    return _to_out(db, warning)


@router.post("/warnings/{warning_id}/acknowledge", response_model=WarningOut)
def acknowledge_warning(
    warning_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.PATIENT)),
) -> WarningOut:
    warning = db.get(MedicationWarning, warning_id)
    if warning is None:
        raise AppError("not_found", "Warning not found.", 404)
    patient = db.get(Patient, warning.patient_id)
    check_portal_access(db, current_user, patient)

    warning.status = WarningStatus.ACKNOWLEDGED
    warning.acknowledged_at = datetime.now(UTC)
    log_action(
        db, action="warning.acknowledged", actor_user_id=current_user.id, entity="medication_warning",
        entity_id=warning.id,
    )
    db.commit()
    db.refresh(warning)
    return _to_out(db, warning)
