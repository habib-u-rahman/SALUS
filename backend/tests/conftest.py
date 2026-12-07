"""Shared pytest fixtures: a TestClient for the FastAPI app.

Belongs to: shared infrastructure (tests/conftest.py), used by every
module's tests.

TODO: once models stop being stubs, add a test-database session fixture
(using settings.TEST_DATABASE_URL) that each test can wrap in a
transaction and roll back.
"""

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client
