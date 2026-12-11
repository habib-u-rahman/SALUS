"""Starting/stopping generator_runs rows and (optionally) admitting a
simulated patient for one to run against - the HTTP-facing half of the
demo generator. generator/runner.py is the half that actually walks a
scenario's reading stream; this module creates the row and hands its id
off to the runner.

Belongs to: Module 1 Data Intake.
"""

import uuid
from datetime import UTC, date, datetime, timedelta

from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.modules.m01_data_intake.generator import scenarios as scenarios_module
from app.modules.m01_data_intake.models.enums import AllergyStatus, GeneratorRunStatus
from app.modules.m01_data_intake.models.generator_run import GeneratorRun
from app.modules.m01_data_intake.models.patient_allergy import PatientAllergy
from app.modules.m08_dashboard.models.patient import Bed, Patient
from app.modules.m08_dashboard.models.ward import Ward
from app.modules.m08_dashboard.services.patients import admit_patient


def admit_simulated_patient(db: Session, *, scenario_key: str) -> Patient:
    scenario = scenarios_module.get(scenario_key)
    template = scenario.patient_template if scenario else None
    if template is None:
        raise AppError(
            "cannot_create_patient",
            "This scenario has no patient template - pass an existing patient_id instead.",
            422,
        )

    bed_and_ward = (
        db.query(Bed, Ward)
        .join(Ward, Ward.id == Bed.ward_id)
        .filter(Bed.is_occupied.is_(False), Ward.is_active.is_(True))
        .order_by(Ward.name, Bed.label)
        .first()
    )
    if bed_and_ward is None:
        raise AppError("no_free_bed", "No free bed is available to admit a simulated patient into.", 409)
    bed, ward = bed_and_ward

    today = date.today()
    date_of_birth = today.replace(year=today.year - template.age_years)
    patient = admit_patient(
        db, full_name=template.full_name, date_of_birth=date_of_birth, sex=template.sex,
        weight_kg=None, ward_id=ward.id, bed_id=bed.id, admission_reason=template.admission_reason,
        attending_doctor_id=None, is_simulated=True,
    )
    if template.allergy:
        db.add(
            PatientAllergy(
                patient_id=patient.id, substance=template.allergy, status=AllergyStatus.ACTIVE,
                recorded_at=datetime.now(UTC),
            )
        )
        db.flush()
    return patient


def start_run(
    db: Session,
    *,
    scenario: str,
    patient_id: uuid.UUID | None,
    create_patient: bool,
    speed_factor: float,
    interval_minutes: int,
    seed: int | None,
    started_by: uuid.UUID,
    physionet_path: str | None = None,
) -> GeneratorRun:
    if scenario != "physionet_replay" and scenarios_module.get(scenario) is None:
        raise AppError("unknown_scenario", f"Unknown scenario: {scenario!r}.", 422)
    if not 1 <= speed_factor <= 600:
        raise AppError("invalid_speed_factor", "speed_factor must be between 1 and 600.", 422)

    if create_patient:
        patient = admit_simulated_patient(db, scenario_key=scenario)
    elif patient_id is not None:
        patient = db.get(Patient, patient_id)
        if patient is None:
            raise AppError("not_found", "Patient not found.", 404)
    else:
        raise AppError(
            "patient_required", "Provide patient_id or set create_patient=true.", 422
        )

    already_running = (
        db.query(GeneratorRun)
        .filter(GeneratorRun.patient_id == patient.id, GeneratorRun.status == GeneratorRunStatus.RUNNING)
        .first()
    )
    if already_running is not None:
        raise AppError(
            "run_already_active", "A generator run is already active for this patient.", 409
        )

    now = datetime.now(UTC)
    run = GeneratorRun(
        scenario=scenario, patient_id=patient.id, speed_factor=speed_factor,
        interval_minutes=interval_minutes, sim_start=now, seed=seed,
        status=GeneratorRunStatus.RUNNING, started_by=started_by, started_at=now,
        source_path=physionet_path if scenario == "physionet_replay" else None,
    )
    db.add(run)
    db.commit()

    from app.modules.m01_data_intake.generator.runner import start_background

    start_background(run.id)
    return run


def stop_run(db: Session, run_id: uuid.UUID) -> GeneratorRun:
    run = db.get(GeneratorRun, run_id)
    if run is None:
        raise AppError("not_found", "Generator run not found.", 404)
    if run.status != GeneratorRunStatus.RUNNING:
        raise AppError("not_running", "This run is not currently running.", 409)

    run.status = GeneratorRunStatus.STOPPED
    run.finished_at = datetime.now(UTC)
    run.error = None
    db.commit()

    from app.modules.m01_data_intake.generator.runner import stop_background

    stop_background(run_id)
    return run


def estimated_finish(run: GeneratorRun, duration_hours: float) -> datetime:
    return run.sim_start + timedelta(hours=duration_hours / run.speed_factor)
