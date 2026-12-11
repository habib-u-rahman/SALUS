"""Combined medicine list: formatting for Figma 09/10/12's plain-language
columns, and add/edit/stop - every change re-runs
m04_riskbridge.services.safety_check.recheck_patient_medicines so
warnings never go stale.

Belongs to: Module 7 Patient Portal.
"""

import uuid
from datetime import UTC, date, datetime

from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.modules.m04_riskbridge.models.medication import (
    Medication,
    MedicationFrequency,
    MedicationSource,
    MedicationStatus,
    MedicationTiming,
    PrescriberType,
)
from app.modules.m04_riskbridge.services.safety_check import recheck_patient_medicines
from app.modules.m08_dashboard.models.patient import Patient
from app.modules.m09_auth_rbac.models.user import User
from app.modules.m10_admin.services.audit import log_action

_FREQUENCY_TEXT = {
    MedicationFrequency.ONCE_DAILY: "Once daily",
    MedicationFrequency.TWICE_DAILY: "Twice daily",
    MedicationFrequency.THREE_TIMES_DAILY: "Three times daily",
    MedicationFrequency.FOUR_TIMES_DAILY: "Four times daily",
    MedicationFrequency.EVERY_X_HOURS: "Every few hours",
    MedicationFrequency.WEEKLY: "Weekly",
    MedicationFrequency.WHEN_NEEDED: "When needed",
}
_TIMING_TEXT = {
    MedicationTiming.BEFORE_MEAL: "before meals",
    MedicationTiming.WITH_MEAL: "with meals",
    MedicationTiming.AFTER_MEAL: "after meals",
    MedicationTiming.BEDTIME: "at bedtime",
}


def display_name(medication: Medication) -> str:
    """"Metformin 500 mg tablet" - the generic/strength/form line under
    the brand name on Figma 10/12."""
    parts = [medication.generic_name[:1].upper() + medication.generic_name[1:]]
    if medication.strength:
        parts.append(medication.strength)
    if medication.form:
        parts.append(medication.form)
    return " ".join(parts)


def how_often_text(medication: Medication) -> str:
    if medication.frequency == MedicationFrequency.WHEN_NEEDED:
        return f"When needed {medication.frequency_note}" if medication.frequency_note else "When needed"
    base = _FREQUENCY_TEXT[medication.frequency]
    timing = _TIMING_TEXT.get(medication.timing)
    if timing:
        return f"{base}, {timing}"
    if medication.frequency_note:
        return f"{base} ({medication.frequency_note})"
    return base


def prescribed_by_text(medication: Medication, db: Session) -> str:
    if medication.prescriber_type == PrescriberType.SELF:
        return "Added by me"
    if medication.prescriber_type == PrescriberType.SALUS_DOCTOR:
        doctor = db.get(User, medication.prescriber_user_id) if medication.prescriber_user_id else None
        name = doctor.full_name if doctor else "Unknown doctor"
        return f"{name} · {medication.prescriber_clinic}" if medication.prescriber_clinic else name
    # external
    name = medication.prescriber_name or "External doctor"
    return f"{name} · {medication.prescriber_clinic}" if medication.prescriber_clinic else name


def prescriber_group_key(medication: Medication) -> str:
    if medication.prescriber_type == PrescriberType.SELF:
        return "self"
    if medication.prescriber_type == PrescriberType.SALUS_DOCTOR:
        return f"doctor:{medication.prescriber_user_id}"
    return f"external:{(medication.prescriber_name or '').lower()}"


def can_edit(medication: Medication) -> bool:
    """Patients may edit/stop only medicines they added themselves - a
    doctor-prescribed medicine's dose/frequency is theirs to change."""
    return medication.source in (MedicationSource.MANUAL, MedicationSource.PHOTO_BOX, MedicationSource.PHOTO_PRESCRIPTION) and (
        medication.prescriber_type == PrescriberType.SELF
    )


def list_medicines(db: Session, patient: Patient, *, q: str | None, status: str | None) -> list[Medication]:
    query = db.query(Medication).filter(Medication.patient_id == patient.id)
    if status:
        query = query.filter(Medication.status == status)
    if q:
        like = f"%{q.strip()}%"
        query = query.filter(
            (Medication.brand_name.ilike(like)) | (Medication.generic_name.ilike(like))
        )
    return query.order_by(Medication.created_at.desc()).all()


def create_medicine(
    db: Session,
    *,
    patient: Patient,
    current_user: User,
    brand_name: str,
    generic_name: str,
    rxcui: str | None,
    strength: str | None,
    form: str,
    dose_text: str,
    frequency: str,
    frequency_note: str | None,
    timing: str,
    prescriber_type: str,
    prescriber_user_id: uuid.UUID | None,
    prescriber_name: str | None,
    prescriber_clinic: str | None,
    start_date: date | None,
    notes: str | None,
    scan_id: uuid.UUID | None,
    source: MedicationSource = MedicationSource.MANUAL,
) -> Medication:
    medication = Medication(
        patient_id=patient.id, brand_name=brand_name, generic_name=generic_name.lower(), rxcui=rxcui,
        strength=strength, form=form, dose_text=dose_text, frequency=frequency,
        frequency_note=frequency_note, timing=timing, prescriber_type=prescriber_type,
        prescriber_user_id=prescriber_user_id, prescriber_name=prescriber_name,
        prescriber_clinic=prescriber_clinic, start_date=start_date or datetime.now(UTC).date(),
        status=MedicationStatus.ACTIVE, source=source, scan_id=scan_id,
        added_by_user_id=current_user.id, notes=notes,
    )
    db.add(medication)
    db.flush()
    log_action(
        db, action="medicine.added", actor_user_id=current_user.id, entity="medication",
        entity_id=medication.id, details={"patient_id": str(patient.id), "brand_name": brand_name},
    )
    recheck_patient_medicines(db, patient.id)
    db.commit()
    db.refresh(medication)
    return medication


def update_medicine(
    db: Session, *, medication: Medication, current_user: User,
    dose_text: str | None, frequency: str | None, frequency_note: str | None,
    timing: str | None, notes: str | None,
) -> Medication:
    if not can_edit(medication):
        raise AppError(
            "ask_your_doctor",
            "This medicine was prescribed by a doctor - ask them before changing the dose.",
            403,
        )
    if dose_text is not None:
        medication.dose_text = dose_text
    if frequency is not None:
        medication.frequency = frequency
    if frequency_note is not None:
        medication.frequency_note = frequency_note
    if timing is not None:
        medication.timing = timing
    if notes is not None:
        medication.notes = notes

    log_action(
        db, action="medicine.changed", actor_user_id=current_user.id, entity="medication",
        entity_id=medication.id, details={"brand_name": medication.brand_name},
    )
    recheck_patient_medicines(db, medication.patient_id)
    db.commit()
    db.refresh(medication)
    return medication


def stop_medicine(db: Session, *, medication: Medication, current_user: User, reason: str | None) -> Medication:
    if not can_edit(medication):
        raise AppError(
            "ask_your_doctor",
            "This medicine was prescribed by a doctor - ask them before stopping it.",
            403,
        )
    if medication.status == MedicationStatus.STOPPED:
        raise AppError("already_stopped", "This medicine is already stopped.", 409)

    medication.status = MedicationStatus.STOPPED
    medication.end_date = datetime.now(UTC).date()
    medication.stopped_reason = reason

    log_action(
        db, action="medicine.stopped", actor_user_id=current_user.id, entity="medication",
        entity_id=medication.id, details={"brand_name": medication.brand_name, "reason": reason},
    )
    recheck_patient_medicines(db, medication.patient_id)
    db.commit()
    db.refresh(medication)
    return medication
