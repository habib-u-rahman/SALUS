"""generator/runner.py with a fake clock (no real sleeping), and that the
"observations.recorded" event is published after each step's commit.

Belongs to: Module 1 Data Intake.
"""

import asyncio
import uuid
from datetime import UTC, datetime

import pytest

from app.core import events
from app.modules.m01_data_intake.generator import runner
from app.modules.m01_data_intake.models.enums import GeneratorRunStatus
from app.modules.m01_data_intake.models.generator_run import GeneratorRun


class _NoCloseSession:
    """Delegates to the test's db_session but ignores close() - run_scenario
    always closes "its" session in a finally block (correct for the real
    SessionLocal() it creates in production), but a test's db_session is
    owned by the db_session fixture and must survive past this call so
    the test can still assert against it afterwards."""

    def __init__(self, session):
        self._session = session

    def __getattr__(self, name):
        return getattr(self._session, name)

    def close(self) -> None:
        pass


@pytest.fixture
def fake_sleep():
    """Records every requested delay instead of actually waiting."""
    calls: list[float] = []

    async def _sleep(seconds: float) -> None:
        calls.append(seconds)

    _sleep.calls = calls
    return _sleep


def _make_run(db_session, patient, *, scenario="stable_patient", speed_factor=1_000_000.0) -> GeneratorRun:
    from app.modules.m09_auth_rbac.models.enums import UserRole
    from app.modules.m09_auth_rbac.models.user import User
    from app.modules.m09_auth_rbac.security import hash_password

    admin = User(
        full_name="Seed Admin", email=f"admin-{uuid.uuid4().hex[:8]}@example.com",
        mobile_number=f"+9230091{uuid.uuid4().int % 100000:05d}", password_hash=hash_password("x"),
        role=UserRole.ADMIN, status="active",
    )
    db_session.add(admin)
    db_session.flush()

    now = datetime.now(UTC)
    run = GeneratorRun(
        scenario=scenario, patient_id=patient.id, speed_factor=speed_factor, interval_minutes=15,
        sim_start=now, seed=1, status=GeneratorRunStatus.RUNNING, started_by=admin.id, started_at=now,
    )
    db_session.add(run)
    db_session.flush()
    return run


def test_runner_finishes_and_writes_observations(db_session, admitted_patient, fake_sleep):
    run = _make_run(db_session, admitted_patient)
    received: list[dict] = []
    events.subscribe("observations.recorded", received.append)

    asyncio.run(runner.run_scenario(run.id, session_factory=lambda: _NoCloseSession(db_session), sleep=fake_sleep))

    db_session.refresh(run)
    assert run.status == GeneratorRunStatus.FINISHED
    assert run.readings_sent > 0
    assert len(fake_sleep.calls) > 0  # it did "sleep" between steps, just not for real
    assert received  # published at least one "observations.recorded" event


def test_runner_handles_unknown_scenario(db_session, admitted_patient, fake_sleep):
    run = _make_run(db_session, admitted_patient, scenario="not_a_real_scenario")
    asyncio.run(runner.run_scenario(run.id, session_factory=lambda: _NoCloseSession(db_session), sleep=fake_sleep))
    db_session.refresh(run)
    assert run.status == GeneratorRunStatus.FAILED
    assert "Unknown scenario" in run.error


def test_runner_stops_when_status_changed_externally(db_session, admitted_patient):
    """Simulates the API's /stop endpoint flipping the status mid-run -
    the runner must notice on its next step and stop writing."""
    run = _make_run(db_session, admitted_patient, speed_factor=1.0)

    steps_taken = {"n": 0}

    async def _sleep_and_stop(_seconds: float) -> None:
        steps_taken["n"] += 1
        if steps_taken["n"] == 2:
            run.status = GeneratorRunStatus.STOPPED
            db_session.flush()

    asyncio.run(runner.run_scenario(run.id, session_factory=lambda: _NoCloseSession(db_session), sleep=_sleep_and_stop))

    db_session.refresh(run)
    assert run.status == GeneratorRunStatus.STOPPED  # runner didn't overwrite it to FINISHED
    assert steps_taken["n"] <= 3  # stopped well before the full ~33-step stable_patient run
