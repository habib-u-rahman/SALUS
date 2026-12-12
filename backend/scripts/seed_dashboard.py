"""Seeds what the doctor and nurse dashboards need on top of
seed_clinical.py --demo:

- assigns Nurse Sadia Batool to the admitted Ward B patients (her "My
  patients" list),
- gives demo patients that have no readings yet 2 hours of stable history
  from Module 1's stable_patient scenario, so their charts are not empty,
- scores every admitted patient (Module 2), so risk and alerts show up
  immediately.

Run after the other two seed scripts:
    python scripts/seed_auth.py --demo
    python scripts/seed_clinical.py --demo
    python scripts/seed_dashboard.py

Safe to run again: existing assignments and readings are kept.

Belongs to: Module 8 Doctor & Nurse Dashboard.
"""

import sys
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.db import models_registry  # noqa: E402, F401 (registers every model)
from app.db.session import SessionLocal  # noqa: E402
from app.modules.m01_data_intake.generator.scenarios import SCENARIOS  # noqa: E402
from app.modules.m01_data_intake.models.observation import Observation  # noqa: E402
from app.modules.m01_data_intake.services.readings import save_generator_value  # noqa: E402
from app.modules.m02_sepsis_prediction.services.scoring import score_and_alert  # noqa: E402
from app.modules.m08_dashboard.models.assignment import Assignment  # noqa: E402
from app.modules.m08_dashboard.models.patient import Patient, PatientStatus  # noqa: E402
from app.modules.m08_dashboard.models.ward import Ward  # noqa: E402
from app.modules.m09_auth_rbac.models.user import User  # noqa: E402

NURSE_EMAIL = "sadia.batool@salus-hospital.pk"
DEMO_WARD = "Ward B - Medicine"
HISTORY_HOURS = 2


def assign_nurse(db) -> None:
    nurse = db.query(User).filter(User.email == NURSE_EMAIL).one_or_none()
    ward = db.query(Ward).filter(Ward.name == DEMO_WARD).one_or_none()
    if nurse is None or ward is None:
        raise SystemExit("Run `python scripts/seed_auth.py --demo` and `seed_clinical.py --demo` first.")
    patients = db.query(Patient).filter(Patient.ward_id == ward.id, Patient.status == PatientStatus.ADMITTED).all()
    for patient in patients:
        exists = (
            db.query(Assignment.id)
            .filter(Assignment.patient_id == patient.id, Assignment.role_in_case == "nurse",
                    Assignment.unassigned_at.is_(None))
            .first()
        )
        if exists:
            continue
        db.add(Assignment(patient_id=patient.id, user_id=nurse.id, role_in_case="nurse",
                          assigned_at=datetime.now(UTC)))
        print(f"Assigned {nurse.full_name} to {patient.full_name} ({patient.mrn})")


def stable_history(db) -> None:
    scenario = SCENARIOS["stable_patient"]
    start = datetime.now(UTC).replace(second=0, microsecond=0) - timedelta(hours=HISTORY_HOURS)
    for patient in db.query(Patient).filter(Patient.status == PatientStatus.ADMITTED, Patient.is_simulated).all():
        if db.query(Observation.id).filter(Observation.patient_id == patient.id).first():
            continue
        seed = int(patient.mrn[-4:]) if patient.mrn[-4:].isdigit() else 1
        count = 0
        panels: dict = {}
        for item in scenario.generate(seed):
            if item.offset_minutes > HISTORY_HOURS * 60:
                continue
            panel = panels.setdefault(item.offset_minutes, uuid.uuid4())
            row = save_generator_value(
                db, patient=patient, generator_run_id=None, key=item.key, value=item.value,
                effective_at=start + timedelta(minutes=item.offset_minutes), panel_id=panel,
            )
            count += row is not None
        print(f"Added {count} stable readings ({HISTORY_HOURS} h) for {patient.full_name}")


def score_everyone(db) -> None:
    for (patient_id,) in db.query(Patient.id).filter(Patient.status == PatientStatus.ADMITTED).all():
        outcome = score_and_alert(db, patient_id)
        if outcome is not None:
            prediction, alert, _ = outcome
            note = " - alert raised" if alert is not None else ""
            print(f"Scored {db.get(Patient, patient_id).full_name}: risk {prediction.risk_score:.0%}{note}")


def main() -> None:
    db = SessionLocal()
    try:
        assign_nurse(db)
        db.commit()
        stable_history(db)
        db.commit()
        score_everyone(db)
        print("Dashboard seeding complete.")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
