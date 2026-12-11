"""The machine/device-facing FHIR API: devices and the demo generator post
FHIR resources here exactly as a real monitor integration would. Accepts
and returns application/fhir+json.

Belongs to: Module 1 Data Intake.
"""

import uuid
from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, Depends, Query
from fastapi.responses import JSONResponse
from fhir.resources.bundle import Bundle
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.events import publish
from app.db.session import get_db
from app.modules.m01_data_intake.fhir.converters import (
    fhir_to_allergy,
    fhir_to_observation,
    patient_to_fhir,
)
from app.modules.m01_data_intake.models.enums import ObservationSource
from app.modules.m01_data_intake.models.observation import Observation
from app.modules.m01_data_intake.models.patient_allergy import PatientAllergy
from app.modules.m01_data_intake.services.readings import save_fhir_fields
from app.modules.m08_dashboard.models.patient import Patient
from app.modules.m09_auth_rbac.models.enums import UserRole
from app.modules.m09_auth_rbac.models.user import User
from app.modules.m09_auth_rbac.permissions import require_patient_access, require_role

router = APIRouter(prefix="/fhir", tags=["fhir"])

FHIR_MEDIA_TYPE = "application/fhir+json"


def _fhir_response(content: dict, status_code: int = 200) -> JSONResponse:
    return JSONResponse(content=content, status_code=status_code, media_type=FHIR_MEDIA_TYPE)


def _patient_id_from_reference(reference: str | None) -> uuid.UUID:
    if not reference or "/" not in reference:
        raise AppError("invalid_fhir", "subject/patient reference is required.", 422)
    raw_id = reference.rsplit("/", 1)[-1]
    try:
        return uuid.UUID(raw_id)
    except ValueError as exc:
        raise AppError("invalid_fhir", f"Invalid patient reference: {reference!r}.", 422) from exc


def _patient_or_404(db: Session, patient_id: uuid.UUID, current_user: User) -> Patient:
    return require_patient_access(patient_id=patient_id, current_user=current_user, db=db)


@router.post("/Observation", status_code=201)
def create_observation(
    resource: dict[str, Any],
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.DOCTOR, UserRole.NURSE)),
) -> JSONResponse:
    patient_id = _patient_id_from_reference((resource.get("subject") or {}).get("reference"))
    patient = _patient_or_404(db, patient_id, current_user)

    fields = fhir_to_observation(resource)
    rows = save_fhir_fields(
        db, patient=patient, fields=fields, fhir_json=resource, source=ObservationSource.FHIR_API,
        entered_by_user_id=current_user.id,
    )
    db.commit()
    publish(
        "observations.recorded",
        {"patient_id": str(patient.id), "panel_id": str(rows[0].panel_id),
         "names": [r.name for r in rows], "source": ObservationSource.FHIR_API.value},
    )
    return _fhir_response(rows[0].fhir_json, status_code=201)


@router.post("", status_code=200)
def submit_bundle(
    bundle_json: dict[str, Any],
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.DOCTOR, UserRole.NURSE)),
) -> JSONResponse:
    try:
        bundle = Bundle.model_validate(bundle_json)
    except ValidationError as exc:
        raise AppError("invalid_fhir", f"Invalid FHIR Bundle: {exc}", 422) from exc

    if bundle.type not in ("batch", "transaction"):
        raise AppError("invalid_fhir", "Bundle.type must be 'batch' or 'transaction'.", 422)

    entries = bundle.entry or []
    results: list[dict[str, Any]] = []
    all_rows: list[Observation] = []
    failed = False

    for entry in entries:
        resource = entry.resource
        resource_dict = resource.model_dump(mode="json", exclude_none=True) if resource else {}
        resource_type = resource_dict.get("resourceType")
        try:
            if resource_type == "Observation":
                patient_id = _patient_id_from_reference(
                    (resource_dict.get("subject") or {}).get("reference")
                )
                patient = _patient_or_404(db, patient_id, current_user)
                fields = fhir_to_observation(resource_dict)
                rows = save_fhir_fields(
                    db, patient=patient, fields=fields, fhir_json=resource_dict,
                    source=ObservationSource.FHIR_API, entered_by_user_id=current_user.id,
                )
                all_rows.extend(rows)
                results.append({"status": "201 Created"})
            elif resource_type == "AllergyIntolerance":
                patient_id = _patient_id_from_reference(
                    (resource_dict.get("patient") or {}).get("reference")
                )
                patient = _patient_or_404(db, patient_id, current_user)
                parsed = fhir_to_allergy(resource_dict)
                row = PatientAllergy(
                    patient_id=patient.id, substance=parsed["substance"], status=parsed["status"],
                    reaction=parsed["reaction"], severity=parsed["severity"],
                    recorded_at=parsed["recorded_at"] or datetime.now(UTC),
                    recorded_by=current_user.id, fhir_json=resource_dict,
                )
                db.add(row)
                db.flush()
                results.append({"status": "201 Created"})
            else:
                raise AppError(
                    "unsupported_resource", f"Unsupported resourceType: {resource_type!r}.", 422
                )
        except AppError as exc:
            failed = True
            results.append({"status": f"{exc.status_code} {exc.code}", "error": exc.message})
            if bundle.type == "transaction":
                break

    if bundle.type == "transaction" and failed:
        db.rollback()
        return _fhir_response(
            {
                "resourceType": "Bundle", "type": "transaction-response",
                "entry": [{"response": r} for r in results],
            },
            status_code=422,
        )

    db.commit()
    for row in all_rows:
        publish(
            "observations.recorded",
            {"patient_id": str(row.patient_id), "panel_id": str(row.panel_id),
             "names": [row.name], "source": row.source.value},
        )
    return _fhir_response(
        {
            "resourceType": "Bundle",
            "type": "batch-response" if bundle.type == "batch" else "transaction-response",
            "entry": [{"response": r} for r in results],
        }
    )


@router.get("/Observation")
def search_observations(
    patient: uuid.UUID = Query(...),
    code: str | None = None,
    date: str | None = Query(None, description="e.g. ge2026-01-01T00:00:00Z"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.DOCTOR, UserRole.NURSE)),
) -> JSONResponse:
    patient_row = _patient_or_404(db, patient, current_user)
    query = db.query(Observation).filter(Observation.patient_id == patient_row.id)
    if code:
        query = query.filter(Observation.code == code)
    if date:
        prefix, value = (date[:2], date[2:]) if date[:2] in ("ge", "le", "gt", "lt") else ("eq", date)
        when = datetime.fromisoformat(value.replace("Z", "+00:00"))
        comparator = {"ge": Observation.effective_at >= when, "le": Observation.effective_at <= when,
                      "gt": Observation.effective_at > when, "lt": Observation.effective_at < when,
                      "eq": Observation.effective_at == when}[prefix]
        query = query.filter(comparator)
    rows = query.order_by(Observation.effective_at.desc()).limit(200).all()
    return _fhir_response(
        {
            "resourceType": "Bundle", "type": "searchset", "total": len(rows),
            "entry": [{"resource": r.fhir_json} for r in rows if r.fhir_json],
        }
    )


@router.get("/Observation/{observation_id}")
def get_observation(
    observation_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.DOCTOR, UserRole.NURSE)),
) -> JSONResponse:
    row = db.get(Observation, observation_id)
    if row is None:
        raise AppError("not_found", "Observation not found.", 404)
    _patient_or_404(db, row.patient_id, current_user)
    return _fhir_response(row.fhir_json or {})


@router.get("/Patient/{patient_id}")
def get_fhir_patient(
    patient_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.DOCTOR, UserRole.NURSE)),
) -> JSONResponse:
    patient = _patient_or_404(db, patient_id, current_user)
    return _fhir_response(
        patient_to_fhir(
            patient_id=str(patient.id), full_name=patient.full_name,
            date_of_birth=patient.date_of_birth, sex=patient.sex.value,
        )
    )
