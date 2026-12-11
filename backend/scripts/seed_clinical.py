"""One-time seed script for Module 1 Data Intake: beds, Ali Raza's
admission (plus 2 hours of pre-loaded history so the dashboard has
something to show immediately), and three stable demo patients.

Must run AFTER `python scripts/seed_auth.py --demo` (needs Ward B -
Medicine, Dr. Farhan Ali, Nurse Sadia Batool, and the ali.raza@example.com
portal account to already exist).

Usage (from backend/, with the venv active and after `alembic upgrade head`):
    python scripts/seed_auth.py --demo
    python scripts/seed_clinical.py --demo

Belongs to: Module 1 Data Intake.
"""

import argparse
import sys
import uuid
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.db import models_registry  # noqa: E402, F401 (registers every model before any query runs)
from app.db.session import SessionLocal  # noqa: E402
from app.modules.m01_data_intake.generator.scenarios import SCENARIOS  # noqa: E402
from app.modules.m01_data_intake.models.enums import (  # noqa: E402
    AllergyStatus,
    GeneratorRunStatus,
)
from app.modules.m01_data_intake.models.generator_run import GeneratorRun  # noqa: E402
from app.modules.m01_data_intake.models.patient_allergy import PatientAllergy  # noqa: E402
from app.modules.m01_data_intake.services.readings import save_generator_value  # noqa: E402
from app.modules.m08_dashboard.models.patient import Bed, Patient  # noqa: E402
from app.modules.m08_dashboard.models.ward import Ward  # noqa: E402
from app.modules.m08_dashboard.services.patients import admit_patient  # noqa: E402
from app.modules.m09_auth_rbac.models.enums import UserRole  # noqa: E402
from app.modules.m09_auth_rbac.models.user import User  # noqa: E402

WARD_BEDS = {
    "Ward B - Medicine": [f"Bed {i}" for i in range(1, 15)],
    "ICU": [f"ICU-{i}" for i in range(1, 7)],
}
PRELOAD_HOURS = 2


def seed_beds(db) -> dict[str, dict[str, Bed]]:
    beds_by_ward: dict[str, dict[str, Bed]] = {}
    for ward_name, labels in WARD_BEDS.items():
        ward = db.query(Ward).filter(Ward.name == ward_name).one_or_none()
        if ward is None:
            print(f"Skipping beds for missing ward: {ward_name} (run seed_auth.py first)")
            continue
        beds_by_ward[ward_name] = {}
        for label in labels:
            bed = (
                db.query(Bed).filter(Bed.ward_id == ward.id, Bed.label == label).one_or_none()
            )
            if bed is None:
                bed = Bed(ward_id=ward.id, label=label, is_icu=(ward_name == "ICU"))
                db.add(bed)
                db.flush()
                print(f"Created bed: {ward_name} / {label}")
            beds_by_ward[ward_name][label] = bed
    return beds_by_ward


def _require_user(db, email: str) -> User:
    user = db.query(User).filter(User.email == email).one_or_none()
    if user is None:
        raise SystemExit(f"Missing user {email} - run `python scripts/seed_auth.py --demo` first.")
    return user


def seed_ali_raza(db, beds_by_ward: dict[str, dict[str, Bed]]) -> Patient:
    existing = db.query(Patient).filter(Patient.mrn == "SAL-000001").one_or_none()
    if existing is not None:
        print("Ali Raza already admitted.")
        return existing

    doctor = _require_user(db, "farhan.ali@salus-hospital.pk")
    patient_user = _require_user(db, "ali.raza@example.com")
    ward = db.query(Ward).filter(Ward.name == "Ward B - Medicine").one()
    bed = beds_by_ward["Ward B - Medicine"]["Bed 12"]

    patient = admit_patient(
        db, full_name="Ali Raza", date_of_birth=date(1958, 3, 14), sex="male", weight_kg=78.0,
        ward_id=ward.id, bed_id=bed.id, admission_reason="Community-acquired pneumonia",
        attending_doctor_id=doctor.id, is_simulated=True, user_id=patient_user.id,
    )
    db.add(
        PatientAllergy(
            patient_id=patient.id, substance="penicillin", status=AllergyStatus.ACTIVE,
            reaction="rash", severity="moderate", recorded_at=datetime.now(UTC),
            recorded_by=doctor.id,
        )
    )
    db.flush()
    print(f"Admitted Ali Raza: {patient.mrn} (Ward B, Bed 12)")
    return patient


def preload_ali_raza_history(db, patient: Patient, admin: User) -> None:
    already = (
        db.query(GeneratorRun)
        .filter(GeneratorRun.patient_id == patient.id, GeneratorRun.scenario == "ali_raza_sepsis")
        .first()
    )
    if already is not None:
        print("Ali Raza history already pre-loaded.")
        return

    scenario = SCENARIOS["ali_raza_sepsis"]
    now = datetime.now(UTC)
    sim_start = now - timedelta(hours=PRELOAD_HOURS)
    run = GeneratorRun(
        scenario="ali_raza_sepsis", patient_id=patient.id, speed_factor=1.0, interval_minutes=15,
        sim_start=sim_start, seed=1, status=GeneratorRunStatus.FINISHED, started_by=admin.id,
        started_at=sim_start, finished_at=now, readings_sent=0,
    )
    db.add(run)
    db.flush()

    count = 0
    for item in scenario.generate(seed=1):
        if item.offset_minutes > PRELOAD_HOURS * 60:
            continue
        effective_at = sim_start + timedelta(minutes=item.offset_minutes)
        row = save_generator_value(
            db, patient=patient, generator_run_id=run.id, key=item.key, value=item.value,
            effective_at=effective_at, panel_id=uuid.uuid4(),
        )
        if row is not None:
            count += 1
    run.readings_sent = count
    db.flush()
    print(f"Pre-loaded {count} observations ({PRELOAD_HOURS}h) for Ali Raza.")


def seed_stable_patients(db, beds_by_ward: dict[str, dict[str, Bed]]) -> None:
    free_bed_b = next(
        (b for b in beds_by_ward.get("Ward B - Medicine", {}).values() if not b.is_occupied), None
    )
    free_beds_icu = [b for b in beds_by_ward.get("ICU", {}).values() if not b.is_occupied]

    templates = [
        ("Nasreen Bibi", date(1975, 6, 1), "female", free_bed_b),
        ("Imran Qureshi", date(1990, 11, 23), "male", free_beds_icu[0] if free_beds_icu else None),
        ("Samina Yousaf", date(1982, 2, 9), "female", free_beds_icu[1] if len(free_beds_icu) > 1 else None),
    ]
    for full_name, dob, sex, bed in templates:
        if bed is None:
            print(f"Skipping {full_name}: no free bed available.")
            continue
        existing = db.query(Patient).filter(Patient.full_name == full_name).one_or_none()
        if existing is not None:
            print(f"{full_name} already admitted.")
            continue
        patient = admit_patient(
            db, full_name=full_name, date_of_birth=dob, sex=sex, weight_kg=None,
            ward_id=bed.ward_id, bed_id=bed.id, admission_reason="Observation",
            attending_doctor_id=None, is_simulated=True,
        )
        print(f"Admitted stable demo patient: {patient.mrn} {full_name}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--demo", action="store_true", help="admit Ali Raza + 3 stable patients")
    args = parser.parse_args()

    db = SessionLocal()
    try:
        beds_by_ward = seed_beds(db)
        db.commit()

        if args.demo:
            admin = db.query(User).filter(User.role == UserRole.ADMIN).one_or_none()
            if admin is None:
                raise SystemExit("No admin user found - run `python scripts/seed_auth.py` first.")
            patient = seed_ali_raza(db, beds_by_ward)
            db.commit()
            preload_ali_raza_history(db, patient, admin)
            db.commit()
            seed_stable_patients(db, beds_by_ward)
            db.commit()

        print("Clinical seeding complete.")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
