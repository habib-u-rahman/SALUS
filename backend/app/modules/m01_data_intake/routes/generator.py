"""The demo generator API: list scenarios, start/stop/inspect runs.

Belongs to: Module 1 Data Intake.
"""

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.db.session import get_db
from app.modules.m01_data_intake.generator.scenarios import SCENARIOS
from app.modules.m01_data_intake.models.generator_run import GeneratorRun
from app.modules.m01_data_intake.schemas.generator import (
    GeneratorRunCreate,
    GeneratorRunOut,
    ScenarioOut,
)
from app.modules.m01_data_intake.services.generator_runs import start_run, stop_run
from app.modules.m09_auth_rbac.models.enums import UserRole
from app.modules.m09_auth_rbac.models.user import User
from app.modules.m09_auth_rbac.permissions import require_role

router = APIRouter(prefix="/generator", tags=["generator"])


@router.get("/scenarios", response_model=list[ScenarioOut])
def list_scenarios(
    _user: User = Depends(require_role(UserRole.DOCTOR, UserRole.ADMIN)),
) -> list[ScenarioOut]:
    return [
        ScenarioOut(key=s.key, description=s.description, duration_hours=s.duration_hours)
        for s in SCENARIOS.values()
    ]


@router.post("/runs", response_model=GeneratorRunOut, status_code=201)
def create_run(
    payload: GeneratorRunCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.DOCTOR, UserRole.ADMIN)),
) -> GeneratorRunOut:
    run = start_run(
        db, scenario=payload.scenario, patient_id=payload.patient_id,
        create_patient=payload.create_patient, speed_factor=payload.speed_factor,
        interval_minutes=payload.interval_minutes, seed=payload.seed,
        started_by=current_user.id, physionet_path=payload.physionet_path,
    )
    return GeneratorRunOut.model_validate(run)


@router.get("/runs", response_model=list[GeneratorRunOut])
def list_runs(
    db: Session = Depends(get_db),
    _user: User = Depends(require_role(UserRole.DOCTOR, UserRole.ADMIN)),
) -> list[GeneratorRunOut]:
    rows = db.query(GeneratorRun).order_by(GeneratorRun.started_at.desc()).limit(100).all()
    return [GeneratorRunOut.model_validate(r) for r in rows]


@router.get("/runs/{run_id}", response_model=GeneratorRunOut)
def get_run(
    run_id: uuid.UUID,
    db: Session = Depends(get_db),
    _user: User = Depends(require_role(UserRole.DOCTOR, UserRole.ADMIN)),
) -> GeneratorRunOut:
    run = db.get(GeneratorRun, run_id)
    if run is None:
        raise AppError("not_found", "Generator run not found.", 404)
    return GeneratorRunOut.model_validate(run)


@router.post("/runs/{run_id}/stop", response_model=GeneratorRunOut)
def stop(
    run_id: uuid.UUID,
    db: Session = Depends(get_db),
    _user: User = Depends(require_role(UserRole.DOCTOR, UserRole.ADMIN)),
) -> GeneratorRunOut:
    run = stop_run(db, run_id)
    return GeneratorRunOut.model_validate(run)
