"""Record vital sign/lab readings (Figma 20), read them back (Figma 21),
and correct a mistaken entry.

Belongs to: Module 1 Data Intake.
"""

import uuid
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.events import publish
from app.db.session import get_db
from app.modules.m01_data_intake.fhir import loinc_codes
from app.modules.m01_data_intake.models.enums import ObservationSource, ObservationStatus
from app.modules.m01_data_intake.models.observation import Observation
from app.modules.m01_data_intake.schemas.observation import (
    EnteredInErrorRequest,
    LabsRequest,
    LatestObservationOut,
    ObservationOut,
    ReadingsCheckResponse,
    ReadingsRequest,
    ReadingsSaveResponse,
    VitalsSeriesOut,
    VitalsSeriesPoint,
)
from app.modules.m01_data_intake.services.readings import check_readings, save_labs, save_readings
from app.modules.m08_dashboard.models.patient import Patient
from app.modules.m09_auth_rbac.models.enums import UserRole
from app.modules.m09_auth_rbac.models.user import User
from app.modules.m09_auth_rbac.permissions import require_patient_access, require_role
from app.modules.m10_admin.services.audit import log_action

router = APIRouter(tags=["observations"])


def _observation_out(row: Observation) -> ObservationOut:
    return ObservationOut(
        id=row.id, name=row.name, code=row.code, category=row.category.value,
        value_num=row.value_num, value_text=row.value_text, unit=row.unit, flags=row.flags or [],
        effective_at=row.effective_at, source=row.source.value, status=row.status.value,
    )


@router.post("/patients/{patient_id}/readings/check", response_model=ReadingsCheckResponse)
def check_patient_readings(
    payload: ReadingsRequest,
    _patient: Patient = Depends(require_patient_access),
    _staff: User = Depends(require_role(UserRole.NURSE, UserRole.DOCTOR)),
) -> ReadingsCheckResponse:
    return check_readings(payload)


@router.post("/patients/{patient_id}/readings", response_model=ReadingsSaveResponse)
def save_patient_readings(
    payload: ReadingsRequest,
    db: Session = Depends(get_db),
    patient: Patient = Depends(require_patient_access),
    staff: User = Depends(require_role(UserRole.NURSE, UserRole.DOCTOR)),
) -> ReadingsSaveResponse:
    rows, news2 = save_readings(
        db, patient=patient, payload=payload, source=ObservationSource.MANUAL,
        entered_by_user_id=staff.id, performer_id=str(staff.id),
    )
    panel_id = rows[0].panel_id
    saved_at = rows[0].received_at
    db.commit()

    publish(
        "observations.recorded",
        {
            "patient_id": str(patient.id), "panel_id": str(panel_id),
            "names": [r.name for r in rows], "source": ObservationSource.MANUAL.value,
        },
    )
    return ReadingsSaveResponse(
        panel_id=panel_id, observations=[_observation_out(r) for r in rows], news2=news2,
        saved_at=saved_at, saved_by=staff.full_name,
    )


@router.post("/patients/{patient_id}/labs", response_model=list[ObservationOut])
def save_patient_labs(
    payload: LabsRequest,
    db: Session = Depends(get_db),
    patient: Patient = Depends(require_patient_access),
    staff: User = Depends(require_role(UserRole.NURSE, UserRole.DOCTOR)),
) -> list[ObservationOut]:
    rows = save_labs(
        db, patient=patient, results=payload.results, entered_by_user_id=staff.id,
        performer_id=str(staff.id),
    )
    panel_id = rows[0].panel_id if rows else None
    db.commit()
    if rows:
        publish(
            "observations.recorded",
            {
                "patient_id": str(patient.id), "panel_id": str(panel_id),
                "names": [r.name for r in rows], "source": ObservationSource.MANUAL.value,
            },
        )
    return [_observation_out(r) for r in rows]


@router.get("/patients/{patient_id}/observations", response_model=list[ObservationOut])
def list_patient_observations(
    name: str | None = None,
    category: str | None = None,
    date_from: datetime | None = Query(None, alias="from"),
    date_to: datetime | None = Query(None, alias="to"),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db),
    patient: Patient = Depends(require_patient_access),
) -> list[ObservationOut]:
    query = db.query(Observation).filter(Observation.patient_id == patient.id)
    if name:
        query = query.filter(Observation.name == name)
    if category:
        query = query.filter(Observation.category == category)
    if date_from:
        query = query.filter(Observation.effective_at >= date_from)
    if date_to:
        query = query.filter(Observation.effective_at <= date_to)
    rows = query.order_by(Observation.effective_at.desc()).limit(limit).all()
    return [_observation_out(r) for r in rows]


@router.get("/patients/{patient_id}/observations/latest", response_model=list[LatestObservationOut])
def latest_patient_observations(
    db: Session = Depends(get_db),
    patient: Patient = Depends(require_patient_access),
) -> list[LatestObservationOut]:
    rows = (
        db.query(Observation)
        .filter(Observation.patient_id == patient.id, Observation.status == ObservationStatus.FINAL)
        .order_by(Observation.name, Observation.effective_at.desc())
        .all()
    )
    now = datetime.now(UTC)
    latest_by_name: dict[str, Observation] = {}
    for row in rows:
        if row.name not in latest_by_name:
            latest_by_name[row.name] = row

    return [
        LatestObservationOut(
            name=row.name, code=row.code, value_num=row.value_num, value_text=row.value_text,
            unit=row.unit, flags=row.flags or [], effective_at=row.effective_at,
            age_seconds=(now - row.effective_at).total_seconds(),
        )
        for row in latest_by_name.values()
    ]


@router.get("/patients/{patient_id}/vitals-series", response_model=list[VitalsSeriesOut])
def patient_vitals_series(
    names: str = Query(..., description="comma-separated measurement keys, e.g. heart_rate,temperature"),
    hours: int = Query(12, ge=1, le=168),
    db: Session = Depends(get_db),
    patient: Patient = Depends(require_patient_access),
) -> list[VitalsSeriesOut]:
    requested = [n.strip() for n in names.split(",") if n.strip()]
    since = datetime.now(UTC) - timedelta(hours=hours)
    series: list[VitalsSeriesOut] = []
    for key in requested:
        measurement = loinc_codes.get(key)
        rows = (
            db.query(Observation)
            .filter(
                Observation.patient_id == patient.id, Observation.name == key,
                Observation.effective_at >= since, Observation.value_num.isnot(None),
                Observation.status == ObservationStatus.FINAL,
            )
            .order_by(Observation.effective_at)
            .all()
        )
        series.append(
            VitalsSeriesOut(
                name=key,
                unit=measurement.unit if measurement else None,
                points=[VitalsSeriesPoint(effective_at=r.effective_at, value=r.value_num) for r in rows],
            )
        )
    return series


@router.patch("/observations/{observation_id}/entered-in-error", response_model=ObservationOut)
def mark_entered_in_error(
    observation_id: uuid.UUID,
    payload: EnteredInErrorRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.NURSE, UserRole.DOCTOR)),
) -> ObservationOut:
    row = db.get(Observation, observation_id)
    if row is None:
        raise AppError("not_found", "Observation not found.", 404)

    is_author = current_user.role == UserRole.NURSE and row.entered_by_user_id == current_user.id
    is_doctor = current_user.role == UserRole.DOCTOR
    if not (is_author or is_doctor):
        raise AppError("forbidden", "You do not have permission to perform this action.", 403)

    row.status = ObservationStatus.ENTERED_IN_ERROR
    row.error_reason = payload.reason

    log_action(
        db, action="observation.entered_in_error", actor_user_id=current_user.id,
        entity="observation", entity_id=row.id, details={"reason": payload.reason},
    )
    db.commit()
    return _observation_out(row)
