"""Shared pytest fixtures: a database session wrapped in a transaction
that is rolled back after every test (so the test suite can safely run
against the same database as development - see TEST_DATABASE_URL in
.env.example), plus a TestClient wired to use that session via a
dependency override.

Belongs to: shared infrastructure (tests/conftest.py), used by every
module's tests.
"""

import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app.api.deps import get_db
from app.core import events
from app.core.config import settings
from app.main import app
from app.modules.m08_dashboard.models.ward import Ward, WardKind
from app.modules.m09_auth_rbac import rate_limit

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
