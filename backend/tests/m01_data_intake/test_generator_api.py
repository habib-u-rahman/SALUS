"""GET /generator/scenarios, POST/GET /generator/runs, POST .../stop -
the HTTP-facing half of the demo generator (services/generator_runs.py).

The background asyncio task itself (actually walking the scenario) is
covered by test_runner.py with a fake clock; here we just check that
starting a run creates the right row and that it's visible/stoppable
through the API without waiting for it to actually finish.

Belongs to: Module 1 Data Intake.
"""

import time

from tests.m01_data_intake.conftest import headers, random_uuid


def test_list_scenarios(client, doctor_user):
    response = client.get("/api/v1/generator/scenarios", headers=headers(doctor_user))
    assert response.status_code == 200
    keys = {s["key"] for s in response.json()}
    assert {"ali_raza_sepsis", "stable_patient", "recovering_patient"} <= keys


def test_nurse_cannot_list_scenarios(client, nurse_user):
    response = client.get("/api/v1/generator/scenarios", headers=headers(nurse_user))
    assert response.status_code == 403


def test_start_run_against_an_existing_patient(client, admitted_patient, doctor_user, db_session):
    response = client.post(
        "/api/v1/generator/runs",
        json={"scenario": "stable_patient", "patient_id": str(admitted_patient.id), "speed_factor": 600},
        headers=headers(doctor_user),
    )
    assert response.status_code == 201, response.json()
    body = response.json()
    assert body["scenario"] == "stable_patient"
    assert body["patient_id"] == str(admitted_patient.id)
    assert body["status"] == "running"

    # Let the background task take its first (fast, speed=600) steps,
    # then stop it so it doesn't keep running past this test.
    time.sleep(0.2)
    stop = client.post(f"/api/v1/generator/runs/{body['id']}/stop", headers=headers(doctor_user))
    assert stop.status_code == 200
    assert stop.json()["status"] == "stopped"


def test_only_one_running_run_per_patient(client, admitted_patient, doctor_user):
    first = client.post(
        "/api/v1/generator/runs",
        json={"scenario": "stable_patient", "patient_id": str(admitted_patient.id), "speed_factor": 600},
        headers=headers(doctor_user),
    )
    assert first.status_code == 201
    second = client.post(
        "/api/v1/generator/runs",
        json={"scenario": "stable_patient", "patient_id": str(admitted_patient.id), "speed_factor": 600},
        headers=headers(doctor_user),
    )
    assert second.status_code == 409
    assert second.json()["error"]["code"] == "run_already_active"

    client.post(f"/api/v1/generator/runs/{first.json()['id']}/stop", headers=headers(doctor_user))


def test_start_run_rejects_unknown_scenario(client, admitted_patient, doctor_user):
    response = client.post(
        "/api/v1/generator/runs",
        json={"scenario": "not_a_real_scenario", "patient_id": str(admitted_patient.id)},
        headers=headers(doctor_user),
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "unknown_scenario"


def test_start_run_rejects_speed_out_of_range(client, admitted_patient, doctor_user):
    response = client.post(
        "/api/v1/generator/runs",
        json={"scenario": "stable_patient", "patient_id": str(admitted_patient.id), "speed_factor": 9999},
        headers=headers(doctor_user),
    )
    assert response.status_code == 422


def test_start_run_requires_patient_id_or_create_patient(client, doctor_user):
    response = client.post(
        "/api/v1/generator/runs", json={"scenario": "stable_patient"}, headers=headers(doctor_user),
    )
    assert response.status_code == 422


def test_create_patient_admits_from_scenario_template(client, ward, doctor_user, db_session):
    """create_patient=true needs a free bed - use the shared `ward`
    fixture's own bed() so it doesn't collide with other tests' beds."""
    from app.modules.m08_dashboard.models.patient import Bed

    free_bed = Bed(ward_id=ward.id, label="Generator-Free-Bed")
    db_session.add(free_bed)
    db_session.flush()

    response = client.post(
        "/api/v1/generator/runs",
        json={"scenario": "ali_raza_sepsis", "create_patient": True, "speed_factor": 600},
        headers=headers(doctor_user),
    )
    assert response.status_code == 201, response.json()
    body = response.json()

    from app.modules.m08_dashboard.models.patient import Patient

    patient = db_session.get(Patient, body["patient_id"])
    assert patient.full_name == "Ali Raza"
    assert patient.is_simulated is True

    client.post(f"/api/v1/generator/runs/{body['id']}/stop", headers=headers(doctor_user))


def test_create_patient_without_free_bed_is_409(client, doctor_user, db_session):
    """Occupies every bed that exists (including ones committed by a prior
    seed script run against this same database - see tests/conftest.py's
    docstring on sharing TEST_DATABASE_URL with development) so the "no
    free bed" path is reachable regardless of what else is in the DB."""
    from app.modules.m08_dashboard.models.patient import Bed

    for row in db_session.query(Bed).all():
        row.is_occupied = True
    db_session.flush()

    response = client.post(
        "/api/v1/generator/runs",
        json={"scenario": "ali_raza_sepsis", "create_patient": True},
        headers=headers(doctor_user),
    )
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "no_free_bed"


def test_list_and_get_run(client, admitted_patient, doctor_user):
    create = client.post(
        "/api/v1/generator/runs",
        json={"scenario": "stable_patient", "patient_id": str(admitted_patient.id), "speed_factor": 600},
        headers=headers(doctor_user),
    )
    run_id = create.json()["id"]

    listed = client.get("/api/v1/generator/runs", headers=headers(doctor_user))
    assert listed.status_code == 200
    assert any(r["id"] == run_id for r in listed.json())

    got = client.get(f"/api/v1/generator/runs/{run_id}", headers=headers(doctor_user))
    assert got.status_code == 200
    assert got.json()["id"] == run_id

    client.post(f"/api/v1/generator/runs/{run_id}/stop", headers=headers(doctor_user))


def test_get_unknown_run_is_404(client, doctor_user):
    response = client.get(f"/api/v1/generator/runs/{random_uuid()}", headers=headers(doctor_user))
    assert response.status_code == 404


def test_stop_a_non_running_run_is_409(client, admitted_patient, doctor_user):
    create = client.post(
        "/api/v1/generator/runs",
        json={"scenario": "stable_patient", "patient_id": str(admitted_patient.id), "speed_factor": 600},
        headers=headers(doctor_user),
    )
    run_id = create.json()["id"]
    client.post(f"/api/v1/generator/runs/{run_id}/stop", headers=headers(doctor_user))

    second_stop = client.post(f"/api/v1/generator/runs/{run_id}/stop", headers=headers(doctor_user))
    assert second_stop.status_code == 409
    assert second_stop.json()["error"]["code"] == "not_running"
