"""POST /fhir/Observation, POST /fhir (Bundle batch vs transaction),
GET /fhir/Observation(?...), GET /fhir/Patient/{id}.

Belongs to: Module 1 Data Intake.
"""

from datetime import UTC, datetime, timedelta

from app.modules.m01_data_intake.fhir.converters import observation_to_fhir
from tests.m01_data_intake.conftest import headers

NOW = datetime.now(UTC).isoformat()


def test_post_fhir_observation(client, admitted_patient, nurse_user, db_session):
    resource = observation_to_fhir(
        patient_id=str(admitted_patient.id), key="heart_rate", value=88,
        effective_at=datetime.now(UTC),
    )
    response = client.post("/api/v1/fhir/Observation", json=resource, headers=headers(nurse_user))
    assert response.status_code == 201, response.json()
    assert response.headers["content-type"].startswith("application/fhir+json")

    from app.modules.m01_data_intake.models.observation import Observation

    row = db_session.query(Observation).filter(Observation.patient_id == admitted_patient.id).first()
    assert row is not None
    assert row.name == "heart_rate"
    assert row.source.value == "fhir_api"


def test_post_fhir_observation_rejects_impossible_value(client, admitted_patient, nurse_user):
    resource = observation_to_fhir(
        patient_id=str(admitted_patient.id), key="heart_rate", value=400,
        effective_at=datetime.now(UTC),
    )
    response = client.post("/api/v1/fhir/Observation", json=resource, headers=headers(nurse_user))
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "impossible_value"


def _bundle(patient_id: str, *, kind: str, hr_values: list[float]) -> dict:
    return {
        "resourceType": "Bundle",
        "type": kind,
        "entry": [
            {
                "resource": observation_to_fhir(
                    patient_id=patient_id, key="heart_rate", value=value,
                    effective_at=datetime.now(UTC) + timedelta(seconds=i),
                )
            }
            for i, value in enumerate(hr_values)
        ],
    }


def test_bundle_batch_saves_valid_entries_and_reports_failed_ones(client, admitted_patient, nurse_user, db_session):
    bundle = _bundle(str(admitted_patient.id), kind="batch", hr_values=[88, 400])  # second is impossible
    response = client.post("/api/v1/fhir", json=bundle, headers=headers(nurse_user))
    assert response.status_code == 200, response.json()
    body = response.json()
    assert body["type"] == "batch-response"
    assert body["entry"][0]["response"]["status"] == "201 Created"
    assert "422" in body["entry"][1]["response"]["status"]

    from app.modules.m01_data_intake.models.observation import Observation

    rows = db_session.query(Observation).filter(Observation.patient_id == admitted_patient.id).all()
    assert len(rows) == 1  # only the valid entry was saved


def test_bundle_transaction_is_all_or_nothing(client, admitted_patient, nurse_user, db_session):
    bundle = _bundle(str(admitted_patient.id), kind="transaction", hr_values=[88, 400])
    response = client.post("/api/v1/fhir", json=bundle, headers=headers(nurse_user))
    assert response.status_code == 422

    from app.modules.m01_data_intake.models.observation import Observation

    rows = db_session.query(Observation).filter(Observation.patient_id == admitted_patient.id).all()
    assert len(rows) == 0  # the valid entry was rolled back too


def test_bundle_rejects_invalid_type(client, admitted_patient, nurse_user):
    bundle = {"resourceType": "Bundle", "type": "searchset", "entry": []}
    response = client.post("/api/v1/fhir", json=bundle, headers=headers(nurse_user))
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "invalid_fhir"


def test_search_observations(client, admitted_patient, nurse_user):
    client.post(
        f"/api/v1/patients/{admitted_patient.id}/readings", json={"heart_rate": 90},
        headers=headers(nurse_user),
    )
    response = client.get(
        "/api/v1/fhir/Observation", params={"patient": str(admitted_patient.id), "code": "8867-4"},
        headers=headers(nurse_user),
    )
    assert response.status_code == 200
    body = response.json()
    assert body["resourceType"] == "Bundle"
    assert body["total"] == 1


def test_get_fhir_patient(client, admitted_patient, nurse_user):
    response = client.get(f"/api/v1/fhir/Patient/{admitted_patient.id}", headers=headers(nurse_user))
    assert response.status_code == 200
    assert response.json()["resourceType"] == "Patient"
