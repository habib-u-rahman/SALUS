"""The portal home screen (Figma 09): greeting, today's doses, warnings
summary, medicines grouped by prescriber, unread notifications.

Belongs to: Module 7 Patient Portal.
"""

from datetime import datetime

from sqlalchemy.orm import Session

from app.modules.m04_riskbridge.models.medication import (
    Medication,
    MedicationStatus,
    MedicationWarning,
    WarningStatus,
)
from app.modules.m07_patient_portal.models.notification import Notification
from app.modules.m07_patient_portal.services.medicines import (
    prescribed_by_text,
    prescriber_group_key,
)
from app.modules.m07_patient_portal.services.reminders import (
    PORTAL_TZ,
    doses_today,
    format_time_12h,
)
from app.modules.m08_dashboard.models.patient import Patient


def _greeting(local_now: datetime) -> str:
    hour = local_now.hour
    if hour < 12:
        return "Good morning"
    if hour < 17:
        return "Good afternoon"
    return "Good evening"


def build_home(db: Session, patient: Patient, now: datetime) -> dict:
    local_now = now.astimezone(PORTAL_TZ)

    open_warnings = (
        db.query(MedicationWarning)
        .filter(MedicationWarning.patient_id == patient.id, MedicationWarning.status == WarningStatus.OPEN)
        .order_by(MedicationWarning.checked_at.desc())
        .all()
    )

    doses = doses_today(db, patient, now)
    today_rows = []
    taken_count = 0
    for dose in doses:
        medication = db.get(Medication, dose.medication_id)
        if dose.status.value == "taken":
            taken_count += 1
        today_rows.append(
            {
                "scheduled_dose_id": dose.id, "time": format_time_12h(dose.due_at),
                "medicine_name": medication.brand_name if medication else "Unknown medicine",
                "dose_text": medication.dose_text if medication else "",
                "timing_note": None, "status": dose.status.value,
            }
        )

    medications = (
        db.query(Medication)
        .filter(Medication.patient_id == patient.id, Medication.status == MedicationStatus.ACTIVE)
        .all()
    )
    groups: dict[str, dict] = {}
    for medication in medications:
        key = prescriber_group_key(medication)
        if key not in groups:
            groups[key] = {"label": prescribed_by_text(medication, db), "count": 0}
        groups[key]["count"] += 1

    unread_count = (
        db.query(Notification)
        .filter(Notification.user_id == patient.user_id, Notification.read_at.is_(None))
        .count()
        if patient.user_id is not None
        else 0
    )

    return {
        "full_name": patient.full_name,
        "greeting": _greeting(local_now),
        "date": local_now.date(),
        "open_warnings_count": len(open_warnings),
        "top_warning_title": open_warnings[0].title if open_warnings else None,
        "today_doses": today_rows,
        "today_taken": taken_count,
        "today_total": len(today_rows),
        "medicines_total": len(medications),
        "prescriber_groups": [{"label": g["label"], "count": g["count"]} for g in groups.values()],
        "unread_notifications": unread_count,
    }
