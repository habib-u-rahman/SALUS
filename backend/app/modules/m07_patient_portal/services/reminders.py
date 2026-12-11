"""Reminders and the scheduled_doses they (or a manual log) produce
(Figma 14). generate_due_doses/notify_due_doses/mark_missed_doses are the
same functions the scheduler (app/scheduler/jobs.py) calls every 5
minutes - written as plain (db, now) functions precisely so a test can
call them with a fixed `now` instead of waiting on a real clock.

Belongs to: Module 7 Patient Portal.
"""

import uuid
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import AppError
from app.modules.m04_riskbridge.models.medication import (
    Medication,
    MedicationFrequency,
    MedicationStatus,
)
from app.modules.m07_patient_portal.models.family_link import FamilyLink, FamilyLinkStatus
from app.modules.m07_patient_portal.models.notification import Notification, NotificationKind
from app.modules.m07_patient_portal.models.reminder import DoseStatus, Reminder, ScheduledDose
from app.modules.m07_patient_portal.services.medicines import display_name
from app.modules.m08_dashboard.models.patient import Patient
from app.modules.m09_auth_rbac.models.user import User

PORTAL_TZ = ZoneInfo(settings.PORTAL_TIMEZONE)
GENERATE_HORIZON_HOURS = 24
MISSED_AFTER_HOURS = 2

_DAY_LABELS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


# --- Reminder CRUD -----------------------------------------------------


def create_reminder(
    db: Session, *, medication: Medication, current_user: User,
    times: list[str], days_of_week: list[int] | None, timing_note: str | None,
) -> Reminder:
    reminder = Reminder(
        medication_id=medication.id, times=times, days_of_week=days_of_week or list(range(7)),
        timing_note=timing_note, active=True, created_by=current_user.id,
    )
    db.add(reminder)
    db.commit()
    db.refresh(reminder)
    return reminder


def update_reminder(
    db: Session, *, reminder: Reminder,
    times: list[str] | None, days_of_week: list[int] | None, timing_note: str | None, active: bool | None,
) -> Reminder:
    if times is not None:
        reminder.times = times
    if days_of_week is not None:
        reminder.days_of_week = days_of_week
    if timing_note is not None:
        reminder.timing_note = timing_note
    if active is not None:
        reminder.active = active
    db.commit()
    db.refresh(reminder)
    return reminder


def deactivate_reminder(db: Session, reminder: Reminder) -> Reminder:
    reminder.active = False
    db.commit()
    db.refresh(reminder)
    return reminder


def list_reminders(db: Session, patient: Patient) -> list[dict]:
    medications = (
        db.query(Medication)
        .filter(Medication.patient_id == patient.id, Medication.status == MedicationStatus.ACTIVE)
        .all()
    )
    reminders = {
        r.medication_id: r
        for r in db.query(Reminder)
        .join(Medication, Medication.id == Reminder.medication_id)
        .filter(Medication.patient_id == patient.id, Reminder.active.is_(True))
        .all()
    }
    rows = []
    for medication in medications:
        reminder = reminders.get(medication.id)
        if reminder is not None:
            rows.append(
                {
                    "id": reminder.id, "medication_id": medication.id, "medicine_name": medication.brand_name,
                    "times": reminder.times, "days_of_week": reminder.days_of_week,
                    "timing_note": reminder.timing_note, "active": reminder.active, "is_prn": False,
                }
            )
        elif medication.frequency == MedicationFrequency.WHEN_NEEDED:
            rows.append(
                {
                    "id": None, "medication_id": medication.id, "medicine_name": medication.brand_name,
                    "times": [], "days_of_week": [], "timing_note": "taken only when needed",
                    "active": True, "is_prn": True,
                }
            )
    return rows


# --- Dose generation / notification (scheduler-facing) -----------------


def generate_due_doses(db: Session, now: datetime) -> int:
    """Creates ScheduledDose rows for the next 24h from every active
    reminder on an active medicine. Idempotent: the (reminder_id, due_at)
    unique constraint means a second call for the same window is a
    no-op, but we check first anyway to avoid a noisy IntegrityError on
    every 5-minute tick."""
    horizon_end = now + timedelta(hours=GENERATE_HORIZON_HOURS)
    created = 0

    reminders = (
        db.query(Reminder)
        .join(Medication, Medication.id == Reminder.medication_id)
        .filter(Reminder.active.is_(True), Medication.status == MedicationStatus.ACTIVE)
        .all()
    )
    for reminder in reminders:
        medication = db.get(Medication, reminder.medication_id)
        day = now.astimezone(PORTAL_TZ).date()
        end_day = horizon_end.astimezone(PORTAL_TZ).date()
        while day <= end_day:
            if day.weekday() in reminder.days_of_week:
                for time_str in reminder.times:
                    hour, minute = (int(part) for part in time_str.split(":"))
                    due_at = datetime.combine(day, time(hour, minute), tzinfo=PORTAL_TZ)
                    if not (now <= due_at <= horizon_end):
                        continue
                    exists = (
                        db.query(ScheduledDose.id)
                        .filter(ScheduledDose.reminder_id == reminder.id, ScheduledDose.due_at == due_at)
                        .first()
                    )
                    if exists is None:
                        db.add(
                            ScheduledDose(
                                reminder_id=reminder.id, medication_id=medication.id,
                                patient_id=medication.patient_id, due_at=due_at, status=DoseStatus.DUE,
                            )
                        )
                        created += 1
            day += timedelta(days=1)
    db.commit()
    return created


def _notify_patient_and_family(db: Session, patient: Patient, *, kind: NotificationKind, title: str, body: str, data: dict) -> None:
    recipients: set[uuid.UUID] = set()
    if patient.user_id is not None:
        recipients.add(patient.user_id)
    family_links = (
        db.query(FamilyLink)
        .filter(
            FamilyLink.patient_id == patient.id, FamilyLink.status == FamilyLinkStatus.ACTIVE,
            FamilyLink.can_get_reminders.is_(True),
        )
        .all()
    )
    recipients.update(link.owner_user_id for link in family_links)

    for user_id in recipients:
        db.add(Notification(user_id=user_id, kind=kind, title=title, body=body, data=data))


def notify_due_doses(db: Session, now: datetime) -> int:
    """Creates a dose_due (or family_dose_due) notification the first
    time a dose becomes due - checked via whether one already exists for
    this scheduled_dose_id, so re-running this every 5 minutes doesn't
    spam the same notification."""
    due_now = (
        db.query(ScheduledDose)
        .filter(ScheduledDose.status == DoseStatus.DUE, ScheduledDose.due_at <= now)
        .all()
    )
    notified = 0
    for dose in due_now:
        already = (
            db.query(Notification.id)
            .filter(
                Notification.kind.in_([NotificationKind.DOSE_DUE, NotificationKind.FAMILY_DOSE_DUE]),
                Notification.data["scheduled_dose_id"].astext == str(dose.id),
            )
            .first()
        )
        if already is not None:
            continue
        medication = db.get(Medication, dose.medication_id)
        patient = db.get(Patient, dose.patient_id)
        _notify_patient_and_family(
            db, patient, kind=NotificationKind.DOSE_DUE, title="Dose due",
            body=f"It's time for {medication.brand_name} ({medication.dose_text}).",
            data={"scheduled_dose_id": str(dose.id), "medication_id": str(medication.id)},
        )
        notified += 1
    db.commit()
    return notified


def mark_missed_doses(db: Session, now: datetime) -> int:
    cutoff = now - timedelta(hours=MISSED_AFTER_HOURS)
    overdue = (
        db.query(ScheduledDose)
        .filter(ScheduledDose.status == DoseStatus.DUE, ScheduledDose.due_at <= cutoff)
        .all()
    )
    for dose in overdue:
        dose.status = DoseStatus.MISSED
        medication = db.get(Medication, dose.medication_id)
        patient = db.get(Patient, dose.patient_id)
        _notify_patient_and_family(
            db, patient, kind=NotificationKind.DOSE_MISSED, title="Missed dose",
            body=f"{medication.brand_name} ({medication.dose_text}) was missed.",
            data={"scheduled_dose_id": str(dose.id), "medication_id": str(medication.id)},
        )
    db.commit()
    return len(overdue)


# --- Patient-facing dose actions ----------------------------------------


def doses_today(db: Session, patient: Patient, now: datetime) -> list[ScheduledDose]:
    local_today = now.astimezone(PORTAL_TZ).date()
    start = datetime.combine(local_today, time.min, tzinfo=PORTAL_TZ)
    end = datetime.combine(local_today, time.max, tzinfo=PORTAL_TZ)
    return (
        db.query(ScheduledDose)
        .filter(ScheduledDose.patient_id == patient.id, ScheduledDose.due_at >= start, ScheduledDose.due_at <= end)
        .order_by(ScheduledDose.due_at)
        .all()
    )


def _get_dose_or_404(db: Session, dose_id: uuid.UUID, patient: Patient) -> ScheduledDose:
    dose = db.get(ScheduledDose, dose_id)
    if dose is None or dose.patient_id != patient.id:
        raise AppError("not_found", "Scheduled dose not found.", 404)
    return dose


def mark_dose_taken(db: Session, *, dose_id: uuid.UUID, patient: Patient, current_user: User) -> ScheduledDose:
    dose = _get_dose_or_404(db, dose_id, patient)
    dose.status = DoseStatus.TAKEN
    dose.responded_at = datetime.now(PORTAL_TZ)
    dose.logged_by_user_id = current_user.id
    db.commit()
    db.refresh(dose)
    return dose


def mark_dose_skipped(db: Session, *, dose_id: uuid.UUID, patient: Patient, current_user: User) -> ScheduledDose:
    dose = _get_dose_or_404(db, dose_id, patient)
    dose.status = DoseStatus.SKIPPED
    dose.responded_at = datetime.now(PORTAL_TZ)
    dose.logged_by_user_id = current_user.id
    db.commit()
    db.refresh(dose)
    return dose


def log_manual_dose(
    db: Session, *, patient: Patient, medication: Medication, current_user: User, taken_at: datetime | None,
) -> ScheduledDose:
    """A PRN/no-reminder dose the patient logs themselves - a
    ScheduledDose with reminder_id=None, due_at=taken_at, already taken."""
    when = taken_at or datetime.now(PORTAL_TZ)
    dose = ScheduledDose(
        reminder_id=None, medication_id=medication.id, patient_id=patient.id, due_at=when,
        status=DoseStatus.TAKEN, responded_at=when, logged_by_user_id=current_user.id,
    )
    db.add(dose)
    db.commit()
    db.refresh(dose)
    return dose


def adherence_week(db: Session, patient: Patient, now: datetime) -> dict:
    local_today = now.astimezone(PORTAL_TZ).date()
    start_date = local_today - timedelta(days=6)
    start = datetime.combine(start_date, time.min, tzinfo=PORTAL_TZ)
    end = datetime.combine(local_today, time.max, tzinfo=PORTAL_TZ)

    doses = (
        db.query(ScheduledDose)
        .filter(
            ScheduledDose.patient_id == patient.id, ScheduledDose.due_at >= start, ScheduledDose.due_at <= end,
            ScheduledDose.reminder_id.isnot(None),  # only scheduled doses count towards adherence, not PRN logs
        )
        .all()
    )
    # Only doses whose time has already passed count towards adherence -
    # a dose due later today (even if still status=DUE) hasn't happened
    # yet, so it shouldn't count against the patient.
    occurred = [d for d in doses if d.due_at <= now]
    taken = sum(1 for d in occurred if d.status == DoseStatus.TAKEN)
    total = len(occurred)
    percent = round(100 * taken / total) if total else 0

    days = []
    for offset in range(7):
        day = start_date + timedelta(days=offset)
        day_doses = [d for d in doses if d.due_at.astimezone(PORTAL_TZ).date() == day]
        is_today = day == local_today
        days.append(
            {
                "date": day.isoformat(),
                "label": "Today" if is_today else _DAY_LABELS[day.weekday()],
                "had_missed": any(d.status == DoseStatus.MISSED for d in day_doses),
                "in_progress": is_today,
            }
        )

    missed = [d for d in doses if d.status == DoseStatus.MISSED]
    return {"percent": percent, "taken": taken, "total": total, "days": days, "missed_doses": missed}


def dose_history(
    db: Session, patient: Patient, *, date_from: datetime | None, date_to: datetime | None, medication_id: uuid.UUID | None,
) -> list[ScheduledDose]:
    query = db.query(ScheduledDose).filter(ScheduledDose.patient_id == patient.id)
    if date_from:
        query = query.filter(ScheduledDose.due_at >= date_from)
    if date_to:
        query = query.filter(ScheduledDose.due_at <= date_to)
    if medication_id:
        query = query.filter(ScheduledDose.medication_id == medication_id)
    return query.order_by(ScheduledDose.due_at.desc()).limit(500).all()


def medicine_name_for(db: Session, medication_id: uuid.UUID) -> str:
    medication = db.get(Medication, medication_id)
    return medication.brand_name if medication else "Unknown medicine"


def format_time_12h(when: datetime) -> str:
    """"9:00 PM" - %-I/%#I (no leading-zero hour) are platform-specific
    strftime extensions (glibc vs Windows), so built by hand instead to
    work identically on Windows (this app's documented dev platform)."""
    local = when.astimezone(PORTAL_TZ)
    hour12 = local.hour % 12 or 12
    return f"{hour12}:{local:%M %p}"


__all__ = [
    "create_reminder", "update_reminder", "deactivate_reminder", "list_reminders",
    "generate_due_doses", "notify_due_doses", "mark_missed_doses",
    "doses_today", "mark_dose_taken", "mark_dose_skipped", "log_manual_dose",
    "adherence_week", "dose_history", "medicine_name_for", "display_name", "format_time_12h",
]
