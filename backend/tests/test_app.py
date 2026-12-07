"""Tests for the FastAPI composition root: every module's router imports
without error and the app reports liveness.

Belongs to: shared infrastructure (tests/test_app.py), not owned by a
single module.
"""

from app.main import app


def test_app_registers_routes():
    """Importing app.main (and therefore every module's router) must not raise."""
    assert len(app.routes) > 0


def test_health_returns_200(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
