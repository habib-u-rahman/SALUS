"""One-time seed script for Module 7 Patient Portal: Ayesha Khan's 5
Figma medicines (producing the Brufen + Disprin warning), her reminders,
7 days of dose history (30 of 33 taken, 3 missed, matching the Figma
adherence card), and her family: her father Rashid Khan (his own SALUS
account, linked) and her daughter Hira Khan (a dependent, no account).

Must run AFTER `python scripts/seed_auth.py --demo` (needs the
Cardiology ward to already exist) and after `alembic upgrade head`.

Usage (from backend/, with the venv active):
    python scripts/seed_portal.py --demo

Belongs to: Module 7 Patient Portal.
"""

import argparse
import sys
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.core.config import settings  # noqa: E402
from app.db import models_registry  # noqa: E402, F401 (registers every model before any query runs)
from app.db.session import SessionLocal  # noqa: E402
from app.modules.m04_riskbridge.models.medication import (  # noqa: E402
    Medication,
    MedicationFrequency,
    MedicationStatus,
    MedicationTiming,
    PrescriberType,
)
from app.modules.m04_riskbridge.services.safety_check import recheck_patient_medicines  # noqa: E402
from app.modules.m07_patient_portal.models.family_link import (  # noqa: E402
    FamilyLink,
    FamilyLinkStatus,
    FamilyRelationship,
)
from app.modules.m07_patient_portal.models.reminder import DoseStatus, Reminder, ScheduledDose  # noqa: E402
from app.modules.m07_patient_portal.services.reminders import PORTAL_TZ  # noqa: E402
from app.modules.m08_dashboard.models.ward import Ward, WardKind  # noqa: E402
from app.modules.m08_dashboard.services.patients import get_or_create_portal_patient  # noqa: E402
from app.modules.m09_auth_rbac.models.enums import (  # noqa: E402
    Gender,
    LicenceType,  # noqa: E402
    UserRole,
    UserStatus,
)
from app.modules.m09_auth_rbac.models.patient_profile import PatientProfile  # noqa: E402
from app.modules.m09_auth_rbac.models.staff_profile import StaffProfile  # noqa: E402
from app.modules.m09_auth_rbac.models.user import User  # noqa: E402
from app.modules.m09_auth_rbac.security import hash_password  # noqa: E402


def _get_or_create_user(db, *, full_name, email, mobile, role, dob=None, gender=None, demo_password=None) -> User:
    user = db.query(User).filter(User.email == email).one_or_none()
    if user is not None:
        return user
    now = datetime.now(UTC)
    user = User(
        full_name=full_name, email=email, mobile_number=mobile, password_hash=hash_password(demo_password),
        role=role, status=UserStatus.ACTIVE, email_verified_at=now, terms_accepted_at=now,
    )
    db.add(user)
    db.flush()
    if role == UserRole.PATIENT and dob is not None:
        db.add(PatientProfile(user_id=user.id, date_of_birth=dob, gender=gender))
    print(f"Created user: {email}")
    return user


def _get_or_create_doctor(db, *, full_name, email, mobile, ward_name, pmdc, demo_password) -> User:
    user = db.query(User).filter(User.email == email).one_or_none()
    if user is not None:
        return user
    ward = db.query(Ward).filter(Ward.name == ward_name).one_or_none()
    if ward is None:
        ward = Ward(name=ward_name, code=ward_name[:4].upper(), kind=WardKind.DEPARTMENT, is_active=True)
        db.add(ward)
        db.flush()
        print(f"Created ward: {ward_name}")

    now = datetime.now(UTC)
    user = User(
        full_name=full_name, email=email, mobile_number=mobile, password_hash=hash_password(demo_password),
        role=UserRole.DOCTOR, status=UserStatus.ACTIVE, email_verified_at=now, terms_accepted_at=now,
    )
    db.add(user)
    db.flush()
    db.add(
        StaffProfile(
            user_id=user.id, licence_type=LicenceType.PMDC, licence_number=pmdc, ward_id=ward.id, checks={},
            reviewed_by=user.id, reviewed_at=now,
        )
    )
    print(f"Created doctor: {email} ({ward_name})")
    return user


def _add_medicine_with_reminder(
    db, *, patient, added_by, brand_name, generic_name, strength, form, dose_text, frequency, timing,
    frequency_note=None, prescriber_type=PrescriberType.SELF, prescriber_user_id=None, prescriber_clinic=None,
    times=None, timing_note=None,
) -> Medication:
    existing = (
        db.query(Medication)
        .filter(Medication.patient_id == patient.id, Medication.brand_name == brand_name)
        .one_or_none()
    )
    if existing is not None:
        return existing

    medication = Medication(
        patient_id=patient.id, brand_name=brand_name, generic_name=generic_name, strength=strength, form=form,
        dose_text=dose_text, frequency=frequency, frequency_note=frequency_note, timing=timing,
        prescriber_type=prescriber_type, prescriber_user_id=prescriber_user_id, prescriber_clinic=prescriber_clinic,
        start_date=date.today() - timedelta(days=30), status=MedicationStatus.ACTIVE,
        added_by_user_id=added_by.id,
    )
    db.add(medication)
    db.flush()
    if times:
        db.add(
            Reminder(
                medication_id=medication.id, times=times, days_of_week=list(range(7)),
                timing_note=timing_note, active=True, created_by=added_by.id,
            )
        )
    print(f"Added medicine: {brand_name} for {patient.full_name}")
    return medication


def seed_ayesha_khan(db) -> None:
    demo_password = settings.DEMO_PASSWORD
    if not demo_password:
        raise SystemExit("Set DEMO_PASSWORD in backend/.env before seeding --demo.")

    ayesha_user = _get_or_create_user(
        db, full_name="Ayesha Khan", email="ayesha.khan@example.com", mobile="+923001234560",
        role=UserRole.PATIENT, dob=date(1988, 4, 2), gender=Gender.FEMALE, demo_password=demo_password,
    )
    patient = get_or_create_portal_patient(db, ayesha_user)

    dr_imran = _get_or_create_doctor(
        db, full_name="Dr. Imran Qureshi", email="imran.qureshi@salus-hospital.pk", mobile="+923001234561",
        ward_name="Diabetes Clinic", pmdc="7001-P", demo_password=demo_password,
    )
    dr_sana = _get_or_create_doctor(
        db, full_name="Dr. Sana Malik", email="sana.malik@salus-hospital.pk", mobile="+923001234562",
        ward_name="Cardiology", pmdc="7002-P", demo_password=demo_password,
    )

    glucophage = _add_medicine_with_reminder(
        db, patient=patient, added_by=ayesha_user, brand_name="Glucophage", generic_name="metformin",
        strength="500 mg", form="tablet", dose_text="1 tablet", frequency=MedicationFrequency.TWICE_DAILY,
        timing=MedicationTiming.WITH_MEAL, prescriber_type=PrescriberType.SALUS_DOCTOR,
        prescriber_user_id=dr_imran.id, prescriber_clinic="Diabetes clinic",
        times=["08:30", "20:30"], timing_note="with meals",
    )
    risek = _add_medicine_with_reminder(
        db, patient=patient, added_by=ayesha_user, brand_name="Risek", generic_name="omeprazole",
        strength="20 mg", form="capsule", dose_text="1 capsule", frequency=MedicationFrequency.ONCE_DAILY,
        timing=MedicationTiming.BEFORE_MEAL, prescriber_type=PrescriberType.SALUS_DOCTOR,
        prescriber_user_id=dr_imran.id, prescriber_clinic="Diabetes clinic",
        times=["07:00"], timing_note="before breakfast",
    )
    concor = _add_medicine_with_reminder(
        db, patient=patient, added_by=ayesha_user, brand_name="Concor", generic_name="bisoprolol",
        strength="5 mg", form="tablet", dose_text="1 tablet", frequency=MedicationFrequency.ONCE_DAILY,
        timing=MedicationTiming.ANY, frequency_note="in the morning", prescriber_type=PrescriberType.SALUS_DOCTOR,
        prescriber_user_id=dr_sana.id, prescriber_clinic="Cardiology",
        times=["08:00"], timing_note="in the morning",
    )
    disprin = _add_medicine_with_reminder(
        db, patient=patient, added_by=ayesha_user, brand_name="Disprin", generic_name="aspirin",
        strength="75 mg", form="tablet", dose_text="1 tablet", frequency=MedicationFrequency.ONCE_DAILY,
        timing=MedicationTiming.AFTER_MEAL, prescriber_type=PrescriberType.SALUS_DOCTOR,
        prescriber_user_id=dr_sana.id, prescriber_clinic="Cardiology",
        times=["13:30"], timing_note="after lunch",
    )
    _add_medicine_with_reminder(
        db, patient=patient, added_by=ayesha_user, brand_name="Brufen", generic_name="ibuprofen",
        strength="400 mg", form="tablet", dose_text="1 tablet", frequency=MedicationFrequency.WHEN_NEEDED,
        frequency_note="for pain", timing=MedicationTiming.ANY, prescriber_type=PrescriberType.SELF,
    )

    db.commit()
    recheck_patient_medicines(db, patient.id)  # opens the Brufen + Disprin interaction warning
    db.commit()

    _seed_dose_history(db, patient, ayesha_user, glucophage, risek, concor, disprin)
    _seed_family(db, ayesha_user, demo_password)


def _seed_dose_history(db, patient, user, glucophage, risek, concor, disprin) -> None:
    already = (
        db.query(ScheduledDose)
        .filter(ScheduledDose.patient_id == patient.id, ScheduledDose.reminder_id.isnot(None))
        .first()
    )
    if already is not None:
        print("Dose history already seeded.")
        return

    reminders = {m.id: db.query(Reminder).filter(Reminder.medication_id == m.id).one() for m in (glucophage, risek, concor, disprin)}
    daily_slots = [
        (glucophage, "08:30"), (glucophage, "20:30"), (risek, "07:00"), (concor, "08:00"), (disprin, "13:30"),
    ]

    # 6 full days (5 slots/day = 30) + a 7th partial day (glucophage x2 +
    # risek x1 = 3 more) = 33 total - matches the Figma "30 of 33" card.
    slots: list[tuple[int, object, str]] = []
    for day_offset in range(6, 0, -1):
        for medication, time_str in daily_slots:
            slots.append((day_offset, medication, time_str))
    for medication, time_str in [(glucophage, "08:30"), (glucophage, "20:30"), (risek, "07:00")]:
        slots.append((7, medication, time_str))

    assert len(slots) == 33, f"expected 33 historical doses, built {len(slots)}"
    missed_indices = {7, 15, 23}  # 3 spread across different days/medicines

    # Built in PORTAL_TZ (Asia/Karachi), matching exactly how a real
    # reminder's "HH:MM" times are interpreted everywhere else
    # (generate_due_doses/adherence_week) - building these in raw UTC
    # instead would shift every dose by Karachi's +5:00 offset, pushing
    # some across a day boundary and throwing off the 7-day window's
    # count (a real bug caught by actually running this seed and
    # checking adherence_week's output against the intended 30 of 33).
    today = datetime.now(PORTAL_TZ).date()
    for i, (day_offset, medication, time_str) in enumerate(slots):
        hour, minute = (int(p) for p in time_str.split(":"))
        due_date = today - timedelta(days=day_offset)
        due_at = datetime(due_date.year, due_date.month, due_date.day, hour, minute, tzinfo=PORTAL_TZ)
        missed = i in missed_indices
        db.add(
            ScheduledDose(
                reminder_id=reminders[medication.id].id, medication_id=medication.id, patient_id=patient.id,
                due_at=due_at, status=DoseStatus.MISSED if missed else DoseStatus.TAKEN,
                responded_at=None if missed else due_at, logged_by_user_id=None if missed else user.id,
            )
        )

    # Today's 5 doses, 3 already taken - the Figma home screen's "Today's
    # doses · 3 of 5 taken".
    today_slots = [(glucophage, "08:30", True), (risek, "07:00", True), (concor, "08:00", True),
                   (disprin, "13:30", False), (glucophage, "20:30", False)]
    for medication, time_str, taken in today_slots:
        hour, minute = (int(p) for p in time_str.split(":"))
        due_at = datetime(today.year, today.month, today.day, hour, minute, tzinfo=PORTAL_TZ)
        db.add(
            ScheduledDose(
                reminder_id=reminders[medication.id].id, medication_id=medication.id, patient_id=patient.id,
                due_at=due_at, status=DoseStatus.TAKEN if taken else DoseStatus.DUE,
                responded_at=due_at if taken else None, logged_by_user_id=user.id if taken else None,
            )
        )

    db.commit()
    print("Seeded 33 historical doses (30 taken, 3 missed) + today's 5 doses (3 taken).")


def _seed_family(db, ayesha_user, demo_password) -> None:
    existing = db.query(FamilyLink).filter(FamilyLink.owner_user_id == ayesha_user.id).first()
    if existing is not None:
        print("Family links already seeded.")
        return

    rashid_user = _get_or_create_user(
        db, full_name="Rashid Khan", email="rashid.khan@example.com", mobile="+923001234563",
        role=UserRole.PATIENT, dob=date(1952, 1, 10), gender=Gender.MALE, demo_password=demo_password,
    )
    rashid_patient = get_or_create_portal_patient(db, rashid_user)
    _add_medicine_with_reminder(
        db, patient=rashid_patient, added_by=rashid_user, brand_name="Norvasc", generic_name="amlodipine",
        strength="5 mg", form="tablet", dose_text="1 tablet", frequency=MedicationFrequency.ONCE_DAILY,
        timing=MedicationTiming.BEDTIME, prescriber_type=PrescriberType.SELF,
        times=["21:00"], timing_note="at bedtime",
    )
    db.add(
        FamilyLink(
            owner_user_id=ayesha_user.id, patient_id=rashid_patient.id, relationship_=FamilyRelationship.FATHER,
            can_view_medicines=True, can_get_reminders=True, status=FamilyLinkStatus.ACTIVE,
            accepted_at=datetime.now(UTC),
        )
    )
    db.commit()
    recheck_patient_medicines(db, rashid_patient.id)
    db.commit()
    print("Linked father: Rashid Khan (active, own account)")

    from app.modules.m08_dashboard.services.patients import add_dependent

    hira_patient = add_dependent(
        db, full_name="Hira Khan", date_of_birth=date.today().replace(year=date.today().year - 9), sex="female",
    )
    db.add(
        FamilyLink(
            owner_user_id=ayesha_user.id, patient_id=hira_patient.id, relationship_=FamilyRelationship.DAUGHTER,
            can_view_medicines=True, can_get_reminders=True, status=FamilyLinkStatus.ACTIVE,
            accepted_at=datetime.now(UTC),
        )
    )
    db.commit()
    _add_medicine_with_reminder(
        db, patient=hira_patient, added_by=ayesha_user, brand_name="Calpol", generic_name="paracetamol",
        strength="120 mg/5 mL", form="syrup", dose_text="5 mL", frequency=MedicationFrequency.ONCE_DAILY,
        timing=MedicationTiming.ANY, prescriber_type=PrescriberType.SELF,
        times=["20:00"], timing_note="in the evening",
    )
    db.commit()
    recheck_patient_medicines(db, hira_patient.id)
    db.commit()
    print("Added dependent: Hira Khan (age 9, no account)")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--demo", action="store_true", help="seed Ayesha Khan's demo medicines/reminders/family")
    args = parser.parse_args()

    db = SessionLocal()
    try:
        if args.demo:
            seed_ayesha_khan(db)
        print("Portal seeding complete.")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
