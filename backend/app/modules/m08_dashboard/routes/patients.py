"""Patient list, admission, discharge, and bed lookup - the minimum
Module 1 needs to attach readings to a real patient. Patient list,
record, timeline, and replay mode are Module 8's own task; this file
stays focused on the admit/discharge/bed-lookup slice.

Belongs to: Module 8 Doctor & Nurse Dashboard (minimal slice).
"""

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.modules.m08_dashboard.models.patient import Bed, Patient
from app.modules.m08_dashboard.models.ward import Ward
from app.modules.m08_dashboard.schemas.patient import (
    AdmitPatientRequest,
    BedOut,
    PatientListResponse,
    PatientOut,
)
from app.modules.m08_dashboard.services.access import visible_patient_ids
from app.modules.m08_dashboard.services.patients import admit_patient, discharge_patient, free_beds
from app.modules.m08_dashboard.websocket.manager import manager
from app.modules.m09_auth_rbac.models.enums import UserRole
from app.modules.m09_auth_rbac.models.staff_profile import StaffProfile
from app.modules.m09_auth_rbac.models.user import User
from app.modules.m09_auth_rbac.permissions import require_patient_access, require_role
from app.modules.m10_admin.services.audit import log_action

router = APIRouter(prefix="/patients", tags=["patients"])
wards_router = APIRouter(prefix="/wards", tags=["wards"])


def _to_out(patient: Patient) -> PatientOut:
    return PatientOut(
        id=patient.id,
        mrn=patient.mrn,
        full_name=patient.full_name,
        date_of_birth=patient.date_of_birth,
        sex=patient.sex.value,
        weight_kg=patient.weight_kg,
        ward_id=patient.ward_id,
        ward_name=patient.ward.name if patient.ward else None,
        bed_id=patient.bed_id,
        bed_label=patient.bed.label if patient.bed else None,
        admitted_at=patient.admitted_at,
        admission_reason=patient.admission_reason,
        attending_doctor_id=patient.attending_doctor_id,
        attending_doctor_name=patient.attending_doctor.full_name if patient.attending_doctor else None,
        status=patient.status.value,
        discharged_at=patient.discharged_at,
        is_simulated=patient.is_simulated,
    )


@router.post("", response_model=PatientOut, status_code=201)
def admit(
    payload: AdmitPatientRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.DOCTOR, UserRole.NURSE)),
) -> PatientOut:
    patient = admit_patient(
        db,
        full_name=payload.full_name,
        date_of_birth=payload.date_of_birth,
        sex=payload.sex,
        weight_kg=payload.weight_kg,
        ward_id=payload.ward_id,
        bed_id=payload.bed_id,
        admission_reason=payload.admission_reason,
        attending_doctor_id=payload.attending_doctor_id,
    )
    log_action(
        db, action="patient.admitted", actor_user_id=current_user.id, entity="patient",
        entity_id=patient.id, details={"mrn": patient.mrn, "ward_id": str(payload.ward_id)},
    )
    db.commit()
    _refresh_connected_scopes_for_ward(db, payload.ward_id, payload.attending_doctor_id)
    return _to_out(patient)


def _refresh_connected_scopes_for_ward(
    db: Session, ward_id: uuid.UUID, attending_doctor_id: uuid.UUID | None
) -> None:
    """A newly admitted patient becomes visible to the ward's staff and to
    their attending doctor (if set) - already-connected WebSocket clients
    cache their visible patient ids at connect time (see websocket/auth.py),
    so without this they'd miss live alerts for this patient until they
    reconnect."""
    connected = manager.connected_users()
    if not connected:
        return
    candidates = {attending_doctor_id} if attending_doctor_id else set()
    candidates |= {
        uid for (uid,) in db.query(StaffProfile.user_id).filter(StaffProfile.ward_id == ward_id).all()
    }
    for uid in candidates & connected:
        user = db.get(User, uid)
        if user is not None:
            manager.refresh_scope(uid, visible_patient_ids(db, user))


@router.get("", response_model=PatientListResponse)
def list_patients(
    ward_id: uuid.UUID | None = None,
    q: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.DOCTOR, UserRole.NURSE)),
) -> PatientListResponse:
    staff_profile = current_user.staff_profile
    query = db.query(Patient)
    if ward_id is not None:
        query = query.filter(Patient.ward_id == ward_id)
    elif staff_profile is not None:
        query = query.filter(Patient.ward_id == staff_profile.ward_id)
    if q:
        like = f"%{q.strip()}%"
        query = query.filter(or_(Patient.full_name.ilike(like), Patient.mrn.ilike(like)))

    rows = query.order_by(Patient.admitted_at.desc()).all()
    return PatientListResponse(items=[_to_out(p) for p in rows], total=len(rows))


@router.get("/{patient_id}", response_model=PatientOut)
def get_patient(patient: Patient = Depends(require_patient_access)) -> PatientOut:
    return _to_out(patient)


@router.post("/{patient_id}/discharge", response_model=PatientOut)
def discharge(
    db: Session = Depends(get_db),
    patient: Patient = Depends(require_patient_access),
    current_user: User = Depends(require_role(UserRole.DOCTOR)),
) -> PatientOut:
    patient = discharge_patient(db, patient)
    log_action(
        db, action="patient.discharged", actor_user_id=current_user.id, entity="patient",
        entity_id=patient.id,
    )
    db.commit()
    return _to_out(patient)


@wards_router.get("/{ward_id}/beds", response_model=list[BedOut])
def list_ward_beds(
    ward_id: uuid.UUID,
    free: bool = False,
    db: Session = Depends(get_db),
    _user: User = Depends(require_role(UserRole.DOCTOR, UserRole.NURSE)),
) -> list[BedOut]:
    ward = db.get(Ward, ward_id)
    if ward is None:
        return []
    if free:
        return [BedOut.model_validate(b) for b in free_beds(db, ward_id)]
    rows = db.query(Bed).filter(Bed.ward_id == ward_id).order_by(Bed.label).all()
    return [BedOut.model_validate(b) for b in rows]
