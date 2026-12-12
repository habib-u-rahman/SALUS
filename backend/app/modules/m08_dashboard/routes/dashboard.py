"""Dashboard endpoints for doctors and nurses (and the patient's own view):
patients ranked by sepsis risk with their latest vitals, a patient's full
summary, nurse assignment, risk history, the early-warning comparison,
the timeline, and a FHIR Bundle export.

Admission, discharge and bed lookup stay in routes/patients.py; readings
and vital-sign series are Module 1's (m01_data_intake/routes/observations.py).

Belongs to: Module 8 Doctor & Nurse Dashboard.
"""

import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.core.errors import AppError
from app.modules.m01_data_intake.fhir.converters import patient_to_fhir
from app.modules.m01_data_intake.models.enums import ObservationStatus
from app.modules.m01_data_intake.models.observation import Observation
from app.modules.m02_sepsis_prediction.schemas.prediction import (
    EarlyWarningComparison,
    PredictionOut,
    prediction_to_out,
)
from app.modules.m08_dashboard.models.assignment import Assignment
from app.modules.m08_dashboard.models.patient import Patient, PatientStatus
from app.modules.m08_dashboard.schemas.dashboard import (
    AssignNurseRequest,
    PatientDetail,
    PatientSummary,
    StaffRef,
    TimelineEvent,
)
from app.modules.m08_dashboard.services import dashboard as svc
from app.modules.m08_dashboard.services.access import (
    assigned_patient_ids,
    get_visible_patient,
    visible_patient_ids,
    visible_patients_query,
)
from app.modules.m08_dashboard.websocket.manager import manager
from app.modules.m09_auth_rbac.models.enums import UserRole, UserStatus
from app.modules.m09_auth_rbac.models.staff_profile import StaffProfile
from app.modules.m09_auth_rbac.models.user import User
from app.modules.m09_auth_rbac.permissions import require_role
from app.modules.m10_admin.services.audit import log_action

router = APIRouter(prefix="/dashboard", tags=["dashboard"])

_staff = require_role(UserRole.DOCTOR, UserRole.NURSE)
_doctor = require_role(UserRole.DOCTOR)


def _risk_key(s: PatientSummary) -> float:
    return s.latest_risk.risk_score if s.latest_risk else -1


@router.get("/patients", response_model=list[PatientSummary])
def list_patients(
    mine: bool = Query(False, description="nurses: only patients assigned to me"),
    db: Session = Depends(get_db),
    user: User = Depends(_staff),
) -> list[PatientSummary]:
    """Admitted patients this doctor/nurse may see, highest sepsis risk first."""
    query = visible_patients_query(db, user).filter(Patient.status == PatientStatus.ADMITTED)
    if mine:
        query = query.filter(Patient.id.in_(assigned_patient_ids(db, user)))
    summaries = [svc.summarize(db, p, me=user) for p in query.all()]
    summaries.sort(key=_risk_key, reverse=True)
    return summaries


@router.get("/me", response_model=PatientDetail)
def my_record(
    db: Session = Depends(get_db),
    user: User = Depends(require_role(UserRole.PATIENT)),
) -> PatientDetail:
    """The signed-in patient's own hospital record."""
    patient = db.query(Patient).filter(Patient.user_id == user.id).one_or_none()
    if patient is None:
        raise AppError("no_record", "You have no hospital record linked to this account yet.", 404)
    return svc.summarize(db, patient, detail=True)


@router.get("/nurses", response_model=list[StaffRef])
def ward_nurses(db: Session = Depends(get_db), user: User = Depends(_staff)) -> list[StaffRef]:
    """Active nurses in the signed-in user's ward (for assignment)."""
    ward_id = user.staff_profile.ward_id if user.staff_profile else None
    nurses = (
        db.query(User)
        .join(StaffProfile, StaffProfile.user_id == User.id)
        .filter(User.role == UserRole.NURSE, User.status == UserStatus.ACTIVE, StaffProfile.ward_id == ward_id)
        .order_by(User.full_name)
        .all()
    )
    return [StaffRef(id=n.id, full_name=n.full_name) for n in nurses]


@router.get("/admission-options")
def admission_options(db: Session = Depends(get_db), user: User = Depends(_staff)) -> dict:
    """What the admission form needs: the user's ward, its free beds, and
    its nurses. Admission itself is POST /patients (routes/patients.py)."""
    from app.modules.m08_dashboard.services.patients import free_beds

    profile = user.staff_profile
    if profile is None or profile.ward_id is None:
        raise AppError("no_ward", "Your account is not linked to a ward.", 400)
    beds = free_beds(db, profile.ward_id)
    return {
        "ward": {"id": str(profile.ward_id), "name": profile.ward.name},
        "beds": [{"id": str(b.id), "label": b.label, "is_icu": b.is_icu} for b in beds],
        "nurses": [n.model_dump(mode="json") for n in ward_nurses(db, user)],
        "sexes": ["male", "female", "other"],
    }


@router.get("/generator-targets")
def generator_targets(
    db: Session = Depends(get_db), user: User = Depends(require_role(UserRole.ADMIN, UserRole.DOCTOR))
) -> list[dict]:
    """Admitted patients the demo generator (Module 1) can drive: every
    admitted patient for an administrator, the doctor's own for a doctor.
    Only names and beds - no clinical data."""
    query = db.query(Patient).filter(Patient.status == PatientStatus.ADMITTED)
    if user.role == UserRole.DOCTOR:
        query = visible_patients_query(db, user).filter(Patient.status == PatientStatus.ADMITTED)
    return [
        {"id": str(p.id), "full_name": p.full_name, "mrn": p.mrn,
         "ward": p.ward.name if p.ward else None, "bed": p.bed.label if p.bed else None}
        for p in query.order_by(Patient.full_name).all()
    ]


@router.get("/patients/{patient_id}", response_model=PatientDetail)
def get_patient(patient_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(_staff)) -> PatientDetail:
    return svc.summarize(db, get_visible_patient(db, user, patient_id), me=user, detail=True)


@router.put("/patients/{patient_id}/nurse", response_model=PatientDetail)
def assign_nurse(
    patient_id: uuid.UUID,
    payload: AssignNurseRequest,
    db: Session = Depends(get_db),
    user: User = Depends(_doctor),
) -> PatientDetail:
    patient = get_visible_patient(db, user, patient_id)
    nurse = db.get(User, payload.nurse_id)
    if nurse is None or nurse.role != UserRole.NURSE or nurse.status != UserStatus.ACTIVE:
        raise AppError("invalid_nurse", "Choose an active nurse.", 422, fields={"nurse_id": "Choose an active nurse."})
    previous = svc.current_nurse(db, patient.id)
    now = datetime.now(UTC)
    db.query(Assignment).filter(
        Assignment.patient_id == patient.id, Assignment.role_in_case == "nurse", Assignment.unassigned_at.is_(None)
    ).update({Assignment.unassigned_at: now}, synchronize_session=False)
    db.add(Assignment(patient_id=patient.id, user_id=nurse.id, role_in_case="nurse", assigned_at=now))
    log_action(db, action="patient.nurse_assigned", actor_user_id=user.id, entity="patient",
               entity_id=patient.id, details={"mrn": patient.mrn, "nurse": nurse.full_name})
    db.commit()
    for uid in {nurse.id, *([previous.id] if previous else [])}:
        u = db.get(User, uid)
        manager.refresh_scope(uid, visible_patient_ids(db, u))
    return svc.summarize(db, patient, me=user, detail=True)


@router.get("/patients/{patient_id}/risk-history", response_model=list[PredictionOut])
def risk_history(
    patient_id: uuid.UUID,
    hours: int = Query(12, ge=1, le=168),
    db: Session = Depends(get_db),
    user: User = Depends(_staff),
) -> list[PredictionOut]:
    patient = get_visible_patient(db, user, patient_id)
    return [prediction_to_out(p) for p in svc.prediction_series(db, patient.id, hours)]


@router.get("/patients/{patient_id}/early-warning", response_model=EarlyWarningComparison)
def early_warning(
    patient_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(_staff)
) -> EarlyWarningComparison:
    patient = get_visible_patient(db, user, patient_id)
    return EarlyWarningComparison(**svc.early_warning(db, patient.id))


@router.get("/patients/{patient_id}/timeline", response_model=list[TimelineEvent])
def patient_timeline(
    patient_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(_staff)
) -> list[TimelineEvent]:
    return svc.timeline(db, get_visible_patient(db, user, patient_id))


@router.get("/patients/{patient_id}/fhir")
def export_fhir(patient_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(_staff)) -> dict:
    """The patient's record as a FHIR collection Bundle: the Patient plus
    every stored Observation exactly as Module 1 saved it."""
    patient = get_visible_patient(db, user, patient_id)
    rows = (
        db.query(Observation)
        .filter(Observation.patient_id == patient.id, Observation.status == ObservationStatus.FINAL)
        .order_by(Observation.effective_at)
        .all()
    )
    entries = [{
        "fullUrl": f"urn:uuid:{patient.id}",
        "resource": patient_to_fhir(patient_id=str(patient.id), full_name=patient.full_name,
                                    date_of_birth=patient.date_of_birth, sex=patient.sex.value),
    }]
    entries += [
        {"fullUrl": f"urn:uuid:{o.id}", "resource": {**o.fhir_json, "id": str(o.id)}}
        for o in rows if o.fhir_json
    ]
    log_action(db, action="patient.fhir_exported", actor_user_id=user.id, entity="patient", entity_id=patient.id)
    db.commit()
    return {"resourceType": "Bundle", "type": "collection", "timestamp": datetime.now(UTC).isoformat(),
            "total": len(entries), "entry": entries}
