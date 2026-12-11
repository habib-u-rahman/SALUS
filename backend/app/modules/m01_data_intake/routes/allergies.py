"""A patient's known allergies.

Belongs to: Module 1 Data Intake.
"""

import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.db.session import get_db
from app.modules.m01_data_intake.fhir.converters import allergy_to_fhir
from app.modules.m01_data_intake.models.patient_allergy import PatientAllergy
from app.modules.m01_data_intake.schemas.allergy import AllergyCreate, AllergyOut, AllergyUpdate
from app.modules.m08_dashboard.models.patient import Patient
from app.modules.m09_auth_rbac.models.enums import UserRole
from app.modules.m09_auth_rbac.models.user import User
from app.modules.m09_auth_rbac.permissions import require_patient_access, require_role
from app.modules.m10_admin.services.audit import log_action

router = APIRouter(tags=["allergies"])


@router.get("/patients/{patient_id}/allergies", response_model=list[AllergyOut])
def list_allergies(
    db: Session = Depends(get_db),
    patient: Patient = Depends(require_patient_access),
) -> list[AllergyOut]:
    rows = (
        db.query(PatientAllergy)
        .filter(PatientAllergy.patient_id == patient.id)
        .order_by(PatientAllergy.recorded_at.desc())
        .all()
    )
    return [AllergyOut.model_validate(r) for r in rows]


@router.post("/patients/{patient_id}/allergies", response_model=AllergyOut, status_code=201)
def add_allergy(
    payload: AllergyCreate,
    db: Session = Depends(get_db),
    patient: Patient = Depends(require_patient_access),
    staff: User = Depends(require_role(UserRole.DOCTOR, UserRole.NURSE)),
) -> AllergyOut:
    now = datetime.now(UTC)
    fhir_json = allergy_to_fhir(
        patient_id=str(patient.id), substance=payload.substance, reaction=payload.reaction,
        severity=payload.severity, recorded_at=now, rxcui=payload.rxcui,
    )
    row = PatientAllergy(
        patient_id=patient.id, substance=payload.substance, rxcui=payload.rxcui,
        reaction=payload.reaction, severity=payload.severity, recorded_at=now,
        recorded_by=staff.id, fhir_json=fhir_json,
    )
    db.add(row)
    db.flush()
    log_action(
        db, action="allergy.recorded", actor_user_id=staff.id, entity="patient_allergy",
        entity_id=row.id, details={"patient_id": str(patient.id), "substance": payload.substance},
    )
    db.commit()
    return AllergyOut.model_validate(row)


@router.patch("/allergies/{allergy_id}", response_model=AllergyOut)
def update_allergy(
    allergy_id: uuid.UUID,
    payload: AllergyUpdate,
    db: Session = Depends(get_db),
    staff: User = Depends(require_role(UserRole.DOCTOR, UserRole.NURSE)),
) -> AllergyOut:
    row = db.get(PatientAllergy, allergy_id)
    if row is None:
        raise AppError("not_found", "Allergy record not found.", 404)

    if payload.reaction is not None:
        row.reaction = payload.reaction
    if payload.severity is not None:
        row.severity = payload.severity
    if payload.status is not None:
        row.status = payload.status

    log_action(
        db, action="allergy.updated", actor_user_id=staff.id, entity="patient_allergy",
        entity_id=row.id,
    )
    db.commit()
    return AllergyOut.model_validate(row)
