"""Admission/discharge and MRN allocation for the minimal patient/bed
slice Module 1 needs.

Belongs to: Module 8 Doctor & Nurse Dashboard (minimal slice).
"""

import uuid
from datetime import UTC, datetime

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.modules.m08_dashboard.models.patient import Bed, Patient, PatientSex, PatientStatus
from app.modules.m08_dashboard.models.ward import Ward


def generate_mrn(db: Session) -> str:
    """Atomically allocates the next MRN from patient_mrn_seq (a real
    Postgres sequence - see the migration), formatted "SAL-000123". A
    sequence (not MAX(mrn)+1) avoids a race between two concurrent
    admissions landing on the same number."""
    next_value = db.execute(text("SELECT nextval('patient_mrn_seq')")).scalar_one()
    return f"SAL-{next_value:06d}"


def admit_patient(
    db: Session,
    *,
    full_name: str,
    date_of_birth,
    sex: str,
    weight_kg: float | None,
    ward_id: uuid.UUID,
    bed_id: uuid.UUID,
    admission_reason: str | None,
    attending_doctor_id: uuid.UUID | None,
    is_simulated: bool = False,
    user_id: uuid.UUID | None = None,
) -> Patient:
    try:
        sex_enum = PatientSex(sex)
    except ValueError as exc:
        raise AppError(
            "invalid_sex", "sex must be male, female, or other.", 422, fields={"sex": "Invalid value."}
        ) from exc

    ward = db.get(Ward, ward_id)
    if ward is None or not ward.is_active:
        raise AppError("invalid_ward", "Select a valid ward.", 422, fields={"ward_id": "Not found or inactive."})

    bed = db.get(Bed, bed_id)
    if bed is None or bed.ward_id != ward_id:
        raise AppError("invalid_bed", "Select a valid bed in that ward.", 422, fields={"bed_id": "Not found in this ward."})
    if bed.is_occupied:
        raise AppError("bed_occupied", "This bed is already occupied.", 409, fields={"bed_id": "Already occupied."})

    patient = Patient(
        mrn=generate_mrn(db),
        full_name=full_name,
        date_of_birth=date_of_birth,
        sex=sex_enum,
        weight_kg=weight_kg,
        ward_id=ward_id,
        bed_id=bed_id,
        admitted_at=datetime.now(UTC),
        admission_reason=admission_reason,
        attending_doctor_id=attending_doctor_id,
        is_simulated=is_simulated,
        user_id=user_id,
    )
    db.add(patient)
    bed.is_occupied = True
    db.flush()
    return patient


def discharge_patient(db: Session, patient: Patient) -> Patient:
    if patient.status == PatientStatus.DISCHARGED:
        raise AppError("already_discharged", "This patient is already discharged.", 409)

    patient.status = PatientStatus.DISCHARGED
    patient.discharged_at = datetime.now(UTC)
    if patient.bed_id is not None:
        bed = db.get(Bed, patient.bed_id)
        if bed is not None:
            bed.is_occupied = False
        patient.bed_id = None
    db.flush()
    return patient


def free_beds(db: Session, ward_id: uuid.UUID) -> list[Bed]:
    return (
        db.query(Bed)
        .filter(Bed.ward_id == ward_id, Bed.is_occupied.is_(False))
        .order_by(Bed.label)
        .all()
    )
