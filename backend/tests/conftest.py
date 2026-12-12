"""Shared pytest fixtures: a database session wrapped in a transaction
that is rolled back after every test (so the test suite can safely run
against the same database as development - see TEST_DATABASE_URL in
.env.example), plus a TestClient wired to use that session via a
dependency override.

Belongs to: shared infrastructure (tests/conftest.py), used by every
module's tests.
"""

import os
import uuid
from datetime import UTC, date, datetime

# No background scheduler threads during tests (must be set before the
# app's settings are first imported).
os.environ["SCHEDULER_ENABLED"] = "false"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine, event  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402

from app.api.deps import get_db  # noqa: E402
from app.core import events  # noqa: E402
from app.core.config import settings  # noqa: E402
from app.main import app  # noqa: E402
from app.modules.m08_dashboard.models.ward import Ward, WardKind  # noqa: E402
from app.modules.m09_auth_rbac import rate_limit  # noqa: E402

engine = create_engine(settings.TEST_DATABASE_URL)


@pytest.fixture(autouse=True)
def _reset_rate_limits():
    rate_limit.reset_all()
    yield
    rate_limit.reset_all()


@pytest.fixture(autouse=True)
def _reset_events():
    events.reset_all()
    yield
    events.reset_all()


@pytest.fixture
def db_session():
    """A Session bound to a connection whose outer transaction is never
    committed - every db.commit() inside a route only releases a nested
    SAVEPOINT, so the whole test's writes vanish at teardown."""
    connection = engine.connect()
    outer_transaction = connection.begin()
    TestSessionLocal = sessionmaker(bind=connection, autoflush=False, autocommit=False)
    session = TestSessionLocal()
    session.begin_nested()

    @event.listens_for(session, "after_transaction_end")
    def _restart_savepoint(sess, transaction):
        if transaction.nested and not transaction._parent.nested:
            sess.begin_nested()

    try:
        yield session
    finally:
        session.close()
        outer_transaction.rollback()
        connection.close()


@pytest.fixture
def ward(db_session):
    """A single active Ward row, unique per test, usable as either the
    doctor "department_id" or nurse "ward_id" field - the API doesn't
    discriminate by WardKind, only existence + is_active."""
    row = Ward(name=f"Test Ward {uuid.uuid4().hex[:8]}", code="T", kind=WardKind.WARD, is_active=True)
    db_session.add(row)
    db_session.flush()
    return row


@pytest.fixture
def client(db_session):
    def _override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.pop(get_db, None)


@pytest.fixture
def outbox(monkeypatch):
    """Captures what would have been emailed (see tests/helpers.py) so
    tests can read a verification code / reset token without the API
    ever returning it - it's only ever stored hashed."""
    from tests.helpers import patch_outbox

    return patch_outbox(monkeypatch)


# ---------------------------------------------------------------------------
# Clinical fixtures (Modules 1, 2, 8, 10): active staff accounts, patients,
# and auth headers, all created inside the per-test transaction.
# ---------------------------------------------------------------------------


@pytest.fixture
def make_user(db_session, ward):
    from app.modules.m09_auth_rbac.models.enums import LicenceType, UserRole, UserStatus
    from app.modules.m09_auth_rbac.models.staff_profile import StaffProfile
    from app.modules.m09_auth_rbac.models.user import User
    from app.modules.m09_auth_rbac.security import hash_password

    def _make(role: str, ward_row=None, status: str = "active"):
        n = uuid.uuid4().hex[:8]
        user = User(
            full_name=f"Test {role.title()} {n}",
            email=f"{role}-{n}@salus-hospital.pk",
            mobile_number=f"+9230{int(n, 16) % 10**8:08d}",
            password_hash=hash_password("Str0ng!Pass"),
            role=UserRole(role),
            status=UserStatus(status),
            email_verified_at=datetime.now(UTC),
        )
        db_session.add(user)
        db_session.flush()
        if role in ("doctor", "nurse"):
            db_session.add(StaffProfile(
                user_id=user.id,
                licence_type=LicenceType.PMDC if role == "doctor" else LicenceType.STAFF_ID,
                licence_number=f"{n[:6]}-P" if role == "doctor" else f"N-{n[:6]}",
                ward_id=(ward_row or ward).id,
                checks={},
            ))
            db_session.flush()
        db_session.refresh(user)
        return user

    return _make


@pytest.fixture
def auth():
    from app.modules.m09_auth_rbac.security import create_access_token

    def _headers(user) -> dict:
        token, _ = create_access_token(str(user.id), user.role.value)
        return {"Authorization": f"Bearer {token}"}

    return _headers


@pytest.fixture
def make_patient(db_session, ward):
    from app.modules.m08_dashboard.models.assignment import Assignment
    from app.modules.m08_dashboard.models.patient import Bed, Patient, PatientSex, PatientStatus

    def _make(nurse=None, ward_row=None, user=None, doctor=None, is_simulated=True):
        w = ward_row or ward
        n = uuid.uuid4().hex[:6]
        bed = Bed(ward_id=w.id, label=f"T-{n}", is_occupied=True)
        db_session.add(bed)
        db_session.flush()
        patient = Patient(
            mrn=f"T{n}", full_name=f"Patient {n}", date_of_birth=date(1980, 1, 1), sex=PatientSex.MALE,
            ward_id=w.id, bed_id=bed.id, status=PatientStatus.ADMITTED, admitted_at=datetime.now(UTC),
            is_simulated=is_simulated, user_id=user.id if user else None,
            attending_doctor_id=doctor.id if doctor else None,
        )
        db_session.add(patient)
        db_session.flush()
        if nurse is not None:
            db_session.add(Assignment(patient_id=patient.id, user_id=nurse.id, role_in_case="nurse",
                                      assigned_at=datetime.now(UTC)))
            db_session.flush()
        db_session.refresh(patient)
        return patient

    return _make


@pytest.fixture
def live_scoring(db_session):
    """Subscribe Module 2 scoring to Module 1's "observations.recorded"
    event, using the test's own session (the autouse _reset_events
    fixture clears subscriptions around every test)."""
    from app.modules.m02_sepsis_prediction.services import scoring

    original = scoring.session_factory
    scoring.session_factory = lambda: db_session
    scoring.register_event_handlers()
    yield
    scoring.session_factory = original


def play_scenario(db_session, patient, scenario_key: str, *, start=None, seed: int = 1) -> int:
    """Feed a Module 1 demo scenario into the database step by step (as
    the generator would, without waiting), scoring after every step.
    Returns the number of readings stored."""
    from datetime import timedelta

    from app.modules.m01_data_intake.generator.scenarios import SCENARIOS
    from app.modules.m01_data_intake.services.readings import save_generator_value
    from app.modules.m02_sepsis_prediction.services.scoring import score_and_alert

    start = start or datetime.now(UTC).replace(microsecond=0) - timedelta(hours=8, minutes=5)
    groups: dict = {}
    for r in SCENARIOS[scenario_key].generate(seed):
        groups.setdefault(r.offset_minutes, []).append(r)
    stored = 0
    for offset in sorted(groups):
        panel = uuid.uuid4()
        for r in groups[offset]:
            row = save_generator_value(db_session, patient=patient, generator_run_id=None, key=r.key,
                                       value=r.value, effective_at=start + timedelta(minutes=offset),
                                       panel_id=panel)
            stored += row is not None
        score_and_alert(db_session, patient.id, commit=False)
    return stored
