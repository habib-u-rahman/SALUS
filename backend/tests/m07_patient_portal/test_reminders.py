"""Scheduler jobs with a fixed clock: dose generation (idempotent),
missed-after-2h, family notifications, and the 7-day adherence numbers.

Belongs to: Module 7 Patient Portal.
"""

import uuid
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

from app.modules.m04_riskbridge.models.medication import MedicationFrequency
from app.modules.m07_patient_portal.models.notification import Notification, NotificationKind
from app.modules.m07_patient_portal.models.reminder import DoseStatus, Reminder, ScheduledDose
from app.modules.m07_patient_portal.services.reminders import (
    adherence_week,
    generate_due_doses,
    mark_missed_doses,
    notify_due_doses,
)
from tests.m01_data_intake.conftest import headers
from tests.m07_patient_portal.conftest import active_family_link, add_medicine

NOW = datetime(2026, 6, 10, 9, 0, tzinfo=ZoneInfo("Asia/Karachi"))


def _make_reminder(db_session, medication, *, times, created_by):
    reminder = Reminder(medication_id=medication.id, times=times, days_of_week=list(range(7)), active=True, created_by=created_by.id)
    db_session.add(reminder)
    db_session.flush()
    return reminder


def test_generate_due_doses_is_idempotent(db_session, owner_patient, owner_user):
    medication = add_medicine(db_session, owner_patient, owner_user)
    _make_reminder(db_session, medication, times=["09:00", "21:00"], created_by=owner_user)

    generate_due_doses(db_session, NOW)
    count_after_first = db_session.query(ScheduledDose).filter_by(medication_id=medication.id).count()
    generate_due_doses(db_session, NOW)
    count_after_second = db_session.query(ScheduledDose).filter_by(medication_id=medication.id).count()

    assert count_after_first > 0
    assert count_after_second == count_after_first


def test_mark_missed_doses_after_two_hours(db_session, owner_patient, owner_user):
    medication = add_medicine(db_session, owner_patient, owner_user)
    reminder = _make_reminder(db_session, medication, times=["06:00"], created_by=owner_user)
    dose = ScheduledDose(
        reminder_id=reminder.id, medication_id=medication.id, patient_id=owner_patient.id,
        due_at=NOW.replace(hour=6, minute=0), status=DoseStatus.DUE,
    )
    db_session.add(dose)
    db_session.flush()

    # mark_missed_doses scans every overdue dose system-wide, not just
    # this patient's, so assert on this specific row rather than the
    # returned count (which also reflects whatever else is in the shared
    # dev database).
    mark_missed_doses(db_session, NOW)

    db_session.refresh(dose)
    assert dose.status == DoseStatus.MISSED


def test_dose_within_two_hours_is_not_missed(db_session, owner_patient, owner_user):
    medication = add_medicine(db_session, owner_patient, owner_user)
    reminder = _make_reminder(db_session, medication, times=["08:00"], created_by=owner_user)
    dose = ScheduledDose(
        reminder_id=reminder.id, medication_id=medication.id, patient_id=owner_patient.id,
        due_at=NOW.replace(hour=8, minute=0), status=DoseStatus.DUE,
    )
    db_session.add(dose)
    db_session.flush()

    mark_missed_doses(db_session, NOW)

    db_session.refresh(dose)
    assert dose.status == DoseStatus.DUE


def test_notify_due_doses_notifies_owner_and_active_family_once(db_session, owner_patient, owner_user, family_user):
    active_family_link(db_session, owner=family_user, patient=owner_patient, can_get_reminders=True)
    medication = add_medicine(db_session, owner_patient, owner_user)
    reminder = _make_reminder(db_session, medication, times=["09:00"], created_by=owner_user)
    dose = ScheduledDose(
        reminder_id=reminder.id, medication_id=medication.id, patient_id=owner_patient.id,
        due_at=NOW, status=DoseStatus.DUE,
    )
    db_session.add(dose)
    db_session.flush()

    # notify_due_doses scans every due dose system-wide, so check this
    # dose's own notifications rather than the global returned count.
    notify_due_doses(db_session, NOW)
    notify_due_doses(db_session, NOW)

    notifications = (
        db_session.query(Notification)
        .filter(
            Notification.kind == NotificationKind.DOSE_DUE,
            Notification.data["scheduled_dose_id"].astext == str(dose.id),
        )
        .all()
    )
    recipients = {n.user_id for n in notifications}
    assert recipients == {owner_user.id, family_user.id}
    assert len(notifications) == 2  # exactly once per recipient, not duplicated on the second call


def test_adherence_week_percent(db_session, owner_patient, owner_user):
    medication = add_medicine(db_session, owner_patient, owner_user)
    reminder = _make_reminder(db_session, medication, times=["09:00"], created_by=owner_user)
    for day_offset, status in [(0, DoseStatus.TAKEN), (1, DoseStatus.TAKEN), (2, DoseStatus.MISSED)]:
        due_at = (NOW - timedelta(days=6 - day_offset)).replace(hour=9, minute=0)
        db_session.add(
            ScheduledDose(
                reminder_id=reminder.id, medication_id=medication.id, patient_id=owner_patient.id,
                due_at=due_at, status=status,
            )
        )
    db_session.flush()

    result = adherence_week(db_session, owner_patient, NOW)

    assert result["taken"] == 2
    assert result["total"] == 3
    assert result["percent"] == 67
    assert len(result["days"]) == 7
    assert result["days"][-1]["label"] == "Today"


def test_create_and_delete_reminder_via_api(client, owner_user, owner_patient, db_session):
    medication = add_medicine(db_session, owner_patient, owner_user)
    response = client.post(
        "/api/v1/portal/reminders",
        json={"medication_id": str(medication.id), "times": ["08:00", "20:00"]},
        headers=headers(owner_user),
    )
    assert response.status_code == 201, response.json()
    reminder_id = response.json()["id"]

    response = client.delete(f"/api/v1/portal/reminders/{reminder_id}", headers=headers(owner_user))
    assert response.status_code == 204
    reminder = db_session.get(Reminder, uuid.UUID(reminder_id))
    assert reminder.active is False


def test_log_prn_dose_via_api(client, owner_user, owner_patient, db_session):
    medication = add_medicine(db_session, owner_patient, owner_user)
    response = client.post(
        "/api/v1/portal/doses/log", json={"medication_id": str(medication.id)}, headers=headers(owner_user),
    )
    assert response.status_code == 201, response.json()
    assert response.json()["status"] == "taken"


def test_mark_dose_taken_via_api(client, owner_user, owner_patient, db_session):
    medication = add_medicine(db_session, owner_patient, owner_user)
    reminder = _make_reminder(db_session, medication, times=["09:00"], created_by=owner_user)
    dose = ScheduledDose(
        reminder_id=reminder.id, medication_id=medication.id, patient_id=owner_patient.id,
        due_at=datetime.now(UTC), status=DoseStatus.DUE,
    )
    db_session.add(dose)
    db_session.flush()

    response = client.post(f"/api/v1/portal/doses/{dose.id}/taken", headers=headers(owner_user))
    assert response.status_code == 200
    assert response.json()["status"] == "taken"


def test_skip_dose_via_api(client, owner_user, owner_patient, db_session):
    medication = add_medicine(db_session, owner_patient, owner_user)
    reminder = _make_reminder(db_session, medication, times=["09:00"], created_by=owner_user)
    dose = ScheduledDose(
        reminder_id=reminder.id, medication_id=medication.id, patient_id=owner_patient.id,
        due_at=datetime.now(UTC), status=DoseStatus.DUE,
    )
    db_session.add(dose)
    db_session.flush()

    response = client.post(f"/api/v1/portal/doses/{dose.id}/skip", headers=headers(owner_user))
    assert response.status_code == 200
    assert response.json()["status"] == "skipped"


def test_list_reminders_includes_prn_row(client, owner_user, owner_patient, db_session):
    scheduled = add_medicine(db_session, owner_patient, owner_user, brand_name="Panadol")
    _make_reminder(db_session, scheduled, times=["09:00"], created_by=owner_user)
    add_medicine(
        db_session, owner_patient, owner_user, brand_name="Brufen",
        frequency=MedicationFrequency.WHEN_NEEDED,
    )

    response = client.get("/api/v1/portal/reminders", headers=headers(owner_user))

    assert response.status_code == 200
    rows = response.json()
    assert len(rows) == 2
    prn_row = next(r for r in rows if r["medicine_name"] == "Brufen")
    assert prn_row["is_prn"] is True
    assert prn_row["id"] is None


def test_update_reminder_via_api(client, owner_user, owner_patient, db_session):
    medication = add_medicine(db_session, owner_patient, owner_user)
    reminder = _make_reminder(db_session, medication, times=["09:00"], created_by=owner_user)

    response = client.patch(
        f"/api/v1/portal/reminders/{reminder.id}", json={"times": ["10:00"]}, headers=headers(owner_user),
    )
    assert response.status_code == 200
    assert response.json()["times"] == ["10:00"]


def test_doses_today_via_api(client, owner_user, owner_patient, db_session):
    medication = add_medicine(db_session, owner_patient, owner_user)
    reminder = _make_reminder(db_session, medication, times=["09:00"], created_by=owner_user)
    db_session.add(
        ScheduledDose(
            reminder_id=reminder.id, medication_id=medication.id, patient_id=owner_patient.id,
            due_at=datetime.now(UTC), status=DoseStatus.DUE,
        )
    )
    db_session.flush()

    response = client.get("/api/v1/portal/doses/today", headers=headers(owner_user))
    assert response.status_code == 200
    assert len(response.json()) == 1


def test_adherence_week_via_api(client, owner_user, owner_patient, db_session):
    medication = add_medicine(db_session, owner_patient, owner_user)
    reminder = _make_reminder(db_session, medication, times=["09:00"], created_by=owner_user)
    db_session.add(
        ScheduledDose(
            reminder_id=reminder.id, medication_id=medication.id, patient_id=owner_patient.id,
            due_at=datetime.now(UTC) - timedelta(hours=1), status=DoseStatus.TAKEN,
        )
    )
    db_session.flush()

    response = client.get("/api/v1/portal/adherence/week", headers=headers(owner_user))
    assert response.status_code == 200
    body = response.json()
    assert body["taken"] == 1
    assert body["total"] == 1


def test_dose_history_via_api(client, owner_user, owner_patient, db_session):
    medication = add_medicine(db_session, owner_patient, owner_user)
    reminder = _make_reminder(db_session, medication, times=["09:00"], created_by=owner_user)
    db_session.add(
        ScheduledDose(
            reminder_id=reminder.id, medication_id=medication.id, patient_id=owner_patient.id,
            due_at=datetime.now(UTC) - timedelta(hours=1), status=DoseStatus.TAKEN,
        )
    )
    db_session.flush()

    response = client.get("/api/v1/portal/doses/history", headers=headers(owner_user))
    assert response.status_code == 200
    assert len(response.json()) == 1
