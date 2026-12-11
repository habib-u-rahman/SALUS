"""POST /patients/{id}/readings(/check), /labs, GET observations endpoints,
entered-in-error, and the access rules (nurse other ward 403, patient own
record only, admin 403).

Belongs to: Module 1 Data Intake.
"""

from datetime import UTC, datetime, timedelta

from app.modules.m01_data_intake.models.observation import Observation
from tests.m01_data_intake.conftest import headers, random_uuid

GOOD_READING = {
    "heart_rate": 118, "systolic_bp": 92, "diastolic_bp": 58, "temperature": 38.9,
    "respiratory_rate": 26, "spo2": 91, "consciousness": "confused",
}


def test_check_readings_returns_labels_and_news2(client, admitted_patient, nurse_user):
    response = client.post(
        f"/api/v1/patients/{admitted_patient.id}/readings/check", json=GOOD_READING,
        headers=headers(nurse_user),
    )
    assert response.status_code == 200, response.json()
    body = response.json()
    assert body["out_of_range_total"] == 6
    assert body["out_of_range_count"] == 6  # every slot is flagged for this worked example
    assert body["news2"]["total"] == 14
    assert body["summary"].startswith(str(body["out_of_range_count"]))


def test_check_readings_does_not_save_anything(client, admitted_patient, nurse_user, db_session):
    client.post(
        f"/api/v1/patients/{admitted_patient.id}/readings/check", json=GOOD_READING,
        headers=headers(nurse_user),
    )
    count = db_session.query(Observation).filter(Observation.patient_id == admitted_patient.id).count()
    assert count == 0


def test_save_readings_persists_and_returns_news2(client, admitted_patient, nurse_user, db_session):
    response = client.post(
        f"/api/v1/patients/{admitted_patient.id}/readings", json=GOOD_READING,
        headers=headers(nurse_user),
    )
    assert response.status_code == 200, response.json()
    body = response.json()
    assert len(body["observations"]) == 7  # 6 vitals + consciousness
    assert body["news2"]["total"] == 14
    assert body["saved_by"] == nurse_user.full_name

    rows = db_session.query(Observation).filter(Observation.patient_id == admitted_patient.id).all()
    assert len(rows) == 7
    assert all(str(r.panel_id) == body["panel_id"] for r in rows)
    assert all(r.fhir_json is not None for r in rows)


def test_save_readings_rejects_impossible_value(client, admitted_patient, nurse_user):
    response = client.post(
        f"/api/v1/patients/{admitted_patient.id}/readings", json={"heart_rate": 400},
        headers=headers(nurse_user),
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "impossible_value"


def test_save_readings_rejects_bp_diastolic_gte_systolic(client, admitted_patient, nurse_user):
    response = client.post(
        f"/api/v1/patients/{admitted_patient.id}/readings",
        json={"systolic_bp": 100, "diastolic_bp": 110}, headers=headers(nurse_user),
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "impossible_value"


def test_save_readings_duplicate_returns_409(client, admitted_patient, nurse_user):
    measured_at = datetime.now(UTC).isoformat()
    payload = {"heart_rate": 80, "measured_at": measured_at}
    first = client.post(
        f"/api/v1/patients/{admitted_patient.id}/readings", json=payload, headers=headers(nurse_user),
    )
    assert first.status_code == 200, first.json()
    second = client.post(
        f"/api/v1/patients/{admitted_patient.id}/readings", json=payload, headers=headers(nurse_user),
    )
    assert second.status_code == 409
    assert second.json()["error"]["code"] == "duplicate_reading"


def test_save_readings_rejects_measured_at_before_admission(client, admitted_patient, nurse_user):
    before = (admitted_patient.admitted_at - timedelta(hours=1)).isoformat()
    response = client.post(
        f"/api/v1/patients/{admitted_patient.id}/readings",
        json={"heart_rate": 80, "measured_at": before}, headers=headers(nurse_user),
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "effective_at_before_admission"


def test_save_readings_requires_at_least_one_value(client, admitted_patient, nurse_user):
    response = client.post(
        f"/api/v1/patients/{admitted_patient.id}/readings", json={}, headers=headers(nurse_user),
    )
    assert response.status_code == 422


def test_save_labs(client, admitted_patient, nurse_user, db_session):
    response = client.post(
        f"/api/v1/patients/{admitted_patient.id}/labs",
        json={"results": [{"name": "lactate", "value": 2.6, "unit": "mmol/L"}]},
        headers=headers(nurse_user),
    )
    assert response.status_code == 200, response.json()
    assert response.json()[0]["name"] == "lactate"
    assert response.json()[0]["flags"] == ["high"]


def test_list_and_latest_observations(client, admitted_patient, nurse_user):
    client.post(
        f"/api/v1/patients/{admitted_patient.id}/readings", json={"heart_rate": 118},
        headers=headers(nurse_user),
    )
    listed = client.get(
        f"/api/v1/patients/{admitted_patient.id}/observations", headers=headers(nurse_user),
    )
    assert listed.status_code == 200
    assert len(listed.json()) == 1

    latest = client.get(
        f"/api/v1/patients/{admitted_patient.id}/observations/latest", headers=headers(nurse_user),
    )
    assert latest.status_code == 200
    assert latest.json()[0]["name"] == "heart_rate"
    assert latest.json()[0]["age_seconds"] >= 0


def test_vitals_series(client, admitted_patient, nurse_user):
    client.post(
        f"/api/v1/patients/{admitted_patient.id}/readings", json={"heart_rate": 90},
        headers=headers(nurse_user),
    )
    response = client.get(
        f"/api/v1/patients/{admitted_patient.id}/vitals-series",
        params={"names": "heart_rate,temperature"}, headers=headers(nurse_user),
    )
    assert response.status_code == 200
    series = {s["name"]: s for s in response.json()}
    assert len(series["heart_rate"]["points"]) == 1
    assert series["heart_rate"]["points"][0]["value"] == 90
    assert series["temperature"]["points"] == []


def test_entered_in_error_by_author_nurse(client, admitted_patient, nurse_user, db_session):
    save = client.post(
        f"/api/v1/patients/{admitted_patient.id}/readings", json={"heart_rate": 90},
        headers=headers(nurse_user),
    )
    observation_id = save.json()["observations"][0]["id"]
    response = client.patch(
        f"/api/v1/observations/{observation_id}/entered-in-error",
        json={"reason": "wrong patient selected"}, headers=headers(nurse_user),
    )
    assert response.status_code == 200, response.json()
    assert response.json()["status"] == "entered_in_error"


def test_entered_in_error_by_other_nurse_forbidden(client, admitted_patient, nurse_user, db_session, ward):
    from app.modules.m09_auth_rbac.models.enums import LicenceType, UserRole
    from app.modules.m09_auth_rbac.models.staff_profile import StaffProfile
    from tests.m01_data_intake.conftest import _make_user

    other_nurse = _make_user(db_session, role=UserRole.NURSE)
    db_session.add(
        StaffProfile(
            user_id=other_nurse.id, licence_type=LicenceType.STAFF_ID, licence_number="N-999",
            ward_id=ward.id, checks={},
        )
    )
    db_session.flush()

    save = client.post(
        f"/api/v1/patients/{admitted_patient.id}/readings", json={"heart_rate": 90},
        headers=headers(nurse_user),
    )
    observation_id = save.json()["observations"][0]["id"]
    response = client.patch(
        f"/api/v1/observations/{observation_id}/entered-in-error",
        json={"reason": "not mine"}, headers=headers(other_nurse),
    )
    assert response.status_code == 403


def test_entered_in_error_by_any_doctor_allowed(client, admitted_patient, nurse_user, doctor_user):
    save = client.post(
        f"/api/v1/patients/{admitted_patient.id}/readings", json={"heart_rate": 90},
        headers=headers(nurse_user),
    )
    observation_id = save.json()["observations"][0]["id"]
    response = client.patch(
        f"/api/v1/observations/{observation_id}/entered-in-error",
        json={"reason": "double-checked"}, headers=headers(doctor_user),
    )
    assert response.status_code == 200


# --- Access rules -----------------------------------------------------------


def test_nurse_in_another_ward_gets_403(client, admitted_patient, other_ward_nurse_user):
    response = client.get(
        f"/api/v1/patients/{admitted_patient.id}", headers=headers(other_ward_nurse_user),
    )
    assert response.status_code == 403


def test_patient_can_only_access_own_record(client, admitted_patient, patient_user, db_session):
    response = client.get(
        f"/api/v1/patients/{admitted_patient.id}", headers=headers(patient_user),
    )
    assert response.status_code == 403

    admitted_patient.user_id = patient_user.id
    db_session.flush()
    response = client.get(
        f"/api/v1/patients/{admitted_patient.id}", headers=headers(patient_user),
    )
    assert response.status_code == 200


def test_admin_cannot_access_clinical_data(client, admitted_patient, admin_user):
    response = client.get(
        f"/api/v1/patients/{admitted_patient.id}", headers=headers(admin_user),
    )
    assert response.status_code == 403


def test_unknown_patient_is_404(client, nurse_user):
    response = client.get(f"/api/v1/patients/{random_uuid()}", headers=headers(nurse_user))
    assert response.status_code == 404


def test_discharged_patient_rejects_new_readings(client, admitted_patient, nurse_user, doctor_user):
    discharge = client.post(
        f"/api/v1/patients/{admitted_patient.id}/discharge", headers=headers(doctor_user),
    )
    assert discharge.status_code == 200, discharge.json()
    response = client.post(
        f"/api/v1/patients/{admitted_patient.id}/readings", json={"heart_rate": 80},
        headers=headers(nurse_user),
    )
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "patient_discharged"
