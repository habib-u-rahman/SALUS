"""Reminders and dose tracking (Figma 14).

Belongs to: Module 7 Patient Portal.
"""

import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.db.session import get_db
from app.modules.m04_riskbridge.models.medication import Medication
from app.modules.m07_patient_portal.models.reminder import Reminder, ScheduledDose
from app.modules.m07_patient_portal.schemas.reminder import (
    AdherenceWeekOut,
    DoseLogRequest,
    DoseOut,
    ReminderCreate,
    ReminderOut,
    ReminderUpdate,
)
from app.modules.m07_patient_portal.services import reminders as reminders_service
from app.modules.m07_patient_portal.services.access import resolve_portal_patient
from app.modules.m08_dashboard.models.patient import Patient
from app.modules.m09_auth_rbac.models.enums import UserRole
from app.modules.m09_auth_rbac.models.user import User
from app.modules.m09_auth_rbac.permissions import check_portal_access, require_role

router = APIRouter(prefix="/portal", tags=["portal-reminders"])


def _dose_out(db: Session, dose: ScheduledDose) -> DoseOut:
    return DoseOut(
        id=dose.id, medication_id=dose.medication_id,
        medicine_name=reminders_service.medicine_name_for(db, dose.medication_id),
        due_at=dose.due_at, status=dose.status.value, responded_at=dose.responded_at,
    )


@router.get("/reminders", response_model=list[ReminderOut])
@router.get("/patients/{patient_id}/reminders", response_model=list[ReminderOut])
def list_reminders(
    patient_id: uuid.UUID | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.PATIENT)),
) -> list[ReminderOut]:
    patient = resolve_portal_patient(db, current_user, patient_id)
    return [ReminderOut(**row) for row in reminders_service.list_reminders(db, patient)]


@router.post("/reminders", response_model=ReminderOut, status_code=201)
def create_reminder(
    payload: ReminderCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.PATIENT)),
) -> ReminderOut:
    medication = db.get(Medication, payload.medication_id)
    if medication is None:
        raise AppError("not_found", "Medicine not found.", 404)
    patient = db.get(Patient, medication.patient_id)
    check_portal_access(db, current_user, patient, write=True)

    reminder = reminders_service.create_reminder(
        db, medication=medication, current_user=current_user, times=payload.times,
        days_of_week=payload.days_of_week, timing_note=payload.timing_note,
    )
    return ReminderOut(
        id=reminder.id, medication_id=medication.id, medicine_name=medication.brand_name,
        times=reminder.times, days_of_week=reminder.days_of_week, timing_note=reminder.timing_note,
        active=reminder.active, is_prn=False,
    )


def _get_reminder_or_404(db: Session, reminder_id: uuid.UUID) -> Reminder:
    reminder = db.get(Reminder, reminder_id)
    if reminder is None:
        raise AppError("not_found", "Reminder not found.", 404)
    return reminder


@router.patch("/reminders/{reminder_id}", response_model=ReminderOut)
def update_reminder(
    reminder_id: uuid.UUID,
    payload: ReminderUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.PATIENT)),
) -> ReminderOut:
    reminder = _get_reminder_or_404(db, reminder_id)
    medication = db.get(Medication, reminder.medication_id)
    patient = db.get(Patient, medication.patient_id)
    check_portal_access(db, current_user, patient, write=True)

    reminder = reminders_service.update_reminder(
        db, reminder=reminder, times=payload.times, days_of_week=payload.days_of_week,
        timing_note=payload.timing_note, active=payload.active,
    )
    return ReminderOut(
        id=reminder.id, medication_id=medication.id, medicine_name=medication.brand_name,
        times=reminder.times, days_of_week=reminder.days_of_week, timing_note=reminder.timing_note,
        active=reminder.active, is_prn=False,
    )


@router.delete("/reminders/{reminder_id}", status_code=204)
def delete_reminder(
    reminder_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.PATIENT)),
) -> None:
    reminder = _get_reminder_or_404(db, reminder_id)
    medication = db.get(Medication, reminder.medication_id)
    patient = db.get(Patient, medication.patient_id)
    check_portal_access(db, current_user, patient, write=True)
    reminders_service.deactivate_reminder(db, reminder)


@router.get("/doses/today", response_model=list[DoseOut])
@router.get("/patients/{patient_id}/doses/today", response_model=list[DoseOut])
def get_doses_today(
    patient_id: uuid.UUID | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.PATIENT)),
) -> list[DoseOut]:
    patient = resolve_portal_patient(db, current_user, patient_id)
    doses = reminders_service.doses_today(db, patient, datetime.now(UTC))
    return [_dose_out(db, d) for d in doses]


def _get_dose_and_patient(db: Session, dose_id: uuid.UUID) -> tuple[ScheduledDose, Patient]:
    dose = db.get(ScheduledDose, dose_id)
    if dose is None:
        raise AppError("not_found", "Scheduled dose not found.", 404)
    patient = db.get(Patient, dose.patient_id)
    return dose, patient


@router.post("/doses/{dose_id}/taken", response_model=DoseOut)
def mark_dose_taken(
    dose_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.PATIENT)),
) -> DoseOut:
    dose, patient = _get_dose_and_patient(db, dose_id)
    check_portal_access(db, current_user, patient, write=True)
    dose = reminders_service.mark_dose_taken(db, dose_id=dose_id, patient=patient, current_user=current_user)
    return _dose_out(db, dose)


@router.post("/doses/{dose_id}/skip", response_model=DoseOut)
def skip_dose(
    dose_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.PATIENT)),
) -> DoseOut:
    dose, patient = _get_dose_and_patient(db, dose_id)
    check_portal_access(db, current_user, patient, write=True)
    dose = reminders_service.mark_dose_skipped(db, dose_id=dose_id, patient=patient, current_user=current_user)
    return _dose_out(db, dose)


@router.post("/doses/log", response_model=DoseOut, status_code=201)
@router.post("/patients/{patient_id}/doses/log", response_model=DoseOut, status_code=201)
def log_dose(
    payload: DoseLogRequest,
    patient_id: uuid.UUID | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.PATIENT)),
) -> DoseOut:
    patient = resolve_portal_patient(db, current_user, patient_id, write=True)
    medication = db.get(Medication, payload.medication_id)
    if medication is None or medication.patient_id != patient.id:
        raise AppError("not_found", "Medicine not found.", 404)
    dose = reminders_service.log_manual_dose(
        db, patient=patient, medication=medication, current_user=current_user, taken_at=payload.taken_at,
    )
    return _dose_out(db, dose)


@router.get("/adherence/week", response_model=AdherenceWeekOut)
@router.get("/patients/{patient_id}/adherence/week", response_model=AdherenceWeekOut)
def get_adherence_week(
    patient_id: uuid.UUID | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.PATIENT)),
) -> AdherenceWeekOut:
    patient = resolve_portal_patient(db, current_user, patient_id)
    result = reminders_service.adherence_week(db, patient, datetime.now(UTC))
    return AdherenceWeekOut(
        percent=result["percent"], taken=result["taken"], total=result["total"], days=result["days"],
        missed_doses=[_dose_out(db, d) for d in result["missed_doses"]],
    )


@router.get("/doses/history", response_model=list[DoseOut])
@router.get("/patients/{patient_id}/doses/history", response_model=list[DoseOut])
def get_dose_history(
    patient_id: uuid.UUID | None = None,
    date_from: datetime | None = Query(None, alias="from"),
    date_to: datetime | None = Query(None, alias="to"),
    medication_id: uuid.UUID | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.PATIENT)),
) -> list[DoseOut]:
    patient = resolve_portal_patient(db, current_user, patient_id)
    doses = reminders_service.dose_history(
        db, patient, date_from=date_from, date_to=date_to, medication_id=medication_id,
    )
    return [_dose_out(db, d) for d in doses]
