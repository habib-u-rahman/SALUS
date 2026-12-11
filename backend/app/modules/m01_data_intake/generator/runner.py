"""Walks one generator_runs row's scenario in (compressed) real time,
saving each time step's readings through the exact same validation path
real data goes through (source=generator). Runs as an asyncio background
task when started from the API, or synchronously from the CLI below.

Belongs to: Module 1 Data Intake.
"""

import argparse
import asyncio
import logging
import uuid
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime, timedelta

from app.db.session import SessionLocal
from app.modules.m01_data_intake.generator import scenarios as scenarios_module
from app.modules.m01_data_intake.models.enums import GeneratorRunStatus
from app.modules.m01_data_intake.models.generator_run import GeneratorRun
from app.modules.m01_data_intake.services.readings import save_generator_value
from app.modules.m08_dashboard.models.patient import Patient

logger = logging.getLogger("app.generator")

Sleep = Callable[[float], Awaitable[None]]

# run_id -> the asyncio Task actually walking it, so the API's "stop" and
# the app's shutdown lifespan can cancel a specific run (or every run).
_active_tasks: dict[uuid.UUID, "asyncio.Task"] = {}

# The app's main event loop, captured once from app.main's lifespan (which
# runs ON that loop). FastAPI executes a plain `def` route in a worker
# thread via run_in_threadpool, so asyncio.create_task() inside start_run()
# would raise "no running event loop" there - this lets start_background()
# hop back onto the loop that actually has one.
_main_loop: "asyncio.AbstractEventLoop | None" = None


def set_main_loop(loop: "asyncio.AbstractEventLoop") -> None:
    global _main_loop
    _main_loop = loop


async def _real_sleep(seconds: float) -> None:
    if seconds > 0:
        await asyncio.sleep(seconds)


def _load_scenario(run: GeneratorRun):
    if run.scenario == "physionet_replay":
        return scenarios_module.physionet_replay_scenario(run.source_path or "")
    return scenarios_module.get(run.scenario)


async def run_scenario(
    run_id: uuid.UUID,
    *,
    session_factory: Callable = SessionLocal,
    sleep: Sleep = _real_sleep,
) -> None:
    """Runs one generator_runs row to completion (or until it's stopped,
    or the app shuts down and cancels this task). `session_factory` and
    `sleep` are both injectable so tests can use a throwaway session and a
    fake clock - a unit test must never really sleep for 8 simulated
    hours, even compressed."""
    db = session_factory()
    try:
        run = db.get(GeneratorRun, run_id)
        if run is None:
            return
        patient = db.get(Patient, run.patient_id)

        scenario = _load_scenario(run)
        if scenario is None:
            run.status = GeneratorRunStatus.FAILED
            run.error = f"Unknown scenario: {run.scenario}"
            run.finished_at = datetime.now(UTC)
            db.commit()
            return

        try:
            readings = scenario.generate(run.seed or 0)
        except FileNotFoundError as exc:
            run.status = GeneratorRunStatus.FAILED
            run.error = str(exc)
            run.finished_at = datetime.now(UTC)
            db.commit()
            return

        groups: dict[float, list] = {}
        for item in readings:
            groups.setdefault(item.offset_minutes, []).append(item)

        previous_offset = 0.0
        for offset in sorted(groups):
            await sleep(max(0.0, (offset - previous_offset) * 60 / run.speed_factor))
            previous_offset = offset

            db.refresh(run)
            if run.status != GeneratorRunStatus.RUNNING:
                return  # stopped externally (or by a previous iteration failing)

            effective_at = run.sim_start + timedelta(minutes=offset)
            panel_id = uuid.uuid4()
            names = []
            for item in groups[offset]:
                row = save_generator_value(
                    db, patient=patient, generator_run_id=run.id, key=item.key,
                    value=item.value, effective_at=effective_at, panel_id=panel_id,
                )
                if row is not None:
                    names.append(row.name)

            run.readings_sent += len(names)
            db.commit()
            if names:
                # Imported here (not at module load) because app.core.events
                # is shared infra this module shouldn't need at import time
                # for the pure-generation half (tests import scenarios/
                # simulator without ever touching the event bus).
                from app.core.events import publish

                publish(
                    "observations.recorded",
                    {"patient_id": str(patient.id), "panel_id": str(panel_id),
                     "names": names, "source": "generator"},
                )

        run.status = GeneratorRunStatus.FINISHED
        run.finished_at = datetime.now(UTC)
        db.commit()
    except Exception as exc:  # noqa: BLE001 - a run failing must never crash the app
        db.rollback()
        run = db.get(GeneratorRun, run_id)
        if run is not None:
            run.status = GeneratorRunStatus.FAILED
            run.error = str(exc)
            run.finished_at = datetime.now(UTC)
            db.commit()
        logger.exception("generator run %s failed", run_id)
    finally:
        db.close()
        _active_tasks.pop(run_id, None)


def start_background(run_id: uuid.UUID) -> None:
    """Called from a sync route (a worker thread) - schedules the actual
    asyncio.create_task() call onto the main loop via call_soon_threadsafe
    instead of calling it directly here, where there is no running loop."""
    if _main_loop is None:
        raise RuntimeError(
            "generator runner has no event loop registered - "
            "app.main's lifespan must call runner.set_main_loop() on startup."
        )

    def _create() -> None:
        _active_tasks[run_id] = asyncio.create_task(run_scenario(run_id))

    _main_loop.call_soon_threadsafe(_create)


def stop_background(run_id: uuid.UUID) -> bool:
    """Also called from a worker thread - Task.cancel() isn't itself
    thread-safe, so it's scheduled onto the main loop too. This is a
    best-effort fast path only: the authoritative stop is
    generator_runs.stop_run() setting status=STOPPED first, which
    run_scenario checks on every single step regardless of whether
    cancellation lands in time."""
    task = _active_tasks.get(run_id)
    if task is not None and _main_loop is not None:
        _main_loop.call_soon_threadsafe(task.cancel)
        return True
    return False


async def stop_all() -> None:
    """Call from app.main's lifespan shutdown - without this, a running
    demo keeps sleeping/writing after the app itself has stopped."""
    for task in list(_active_tasks.values()):
        task.cancel()
    _active_tasks.clear()


def _cli_main() -> None:
    parser = argparse.ArgumentParser(description="Run a Module 1 demo scenario from the command line.")
    parser.add_argument("--scenario", required=True, help="e.g. ali_raza_sepsis, stable_patient, physionet_replay")
    parser.add_argument("--speed", type=float, default=240.0, help="e.g. 240 = 8 hours in 2 minutes")
    parser.add_argument("--interval", type=float, default=15.0, help="minutes between vitals readings")
    parser.add_argument("--patient", required=True, help='an existing patient UUID, or "new" to admit one')
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--path", help="PhysioNet .psv file path (physionet_replay only)")
    args = parser.parse_args()

    from app.modules.m01_data_intake.services.generator_runs import admit_simulated_patient
    from app.modules.m09_auth_rbac.models.enums import UserRole
    from app.modules.m09_auth_rbac.models.user import User

    db = SessionLocal()
    try:
        if args.patient == "new":
            patient = admit_simulated_patient(db, scenario_key=args.scenario)
        else:
            patient = db.get(Patient, uuid.UUID(args.patient))
            if patient is None:
                raise SystemExit(f"Patient not found: {args.patient}")

        admin = db.query(User).filter(User.role == UserRole.ADMIN).first()
        if admin is None:
            raise SystemExit("No admin user found - run scripts/seed_auth.py first.")

        now = datetime.now(UTC)
        run = GeneratorRun(
            scenario=args.scenario, patient_id=patient.id, speed_factor=args.speed,
            interval_minutes=args.interval, sim_start=now, seed=args.seed,
            status=GeneratorRunStatus.RUNNING, started_by=admin.id, started_at=now,
            source_path=args.path,
        )
        db.add(run)
        db.commit()
        run_id = run.id
        print(f"Starting run {run_id} (scenario={args.scenario}, speed=x{args.speed}, patient={patient.full_name})")
    finally:
        db.close()

    asyncio.run(run_scenario(run_id))
    print("Done.")


if __name__ == "__main__":
    _cli_main()
