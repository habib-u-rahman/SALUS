"""The minimal Module 8 patient/bed slice Module 1 needs: admit, list,
get, discharge, and bed lookup.

Belongs to: Module 8 Doctor & Nurse Dashboard (minimal slice tests).
"""

from tests.m01_data_intake.conftest import headers, random_uuid


def test_admit_patient(client, ward, bed, doctor_user):
    response = client.post(
        "/api/v1/patients",
        json={
            "full_name": "New Patient", "date_of_birth": "1985-02-20", "sex": "female",
            "ward_id": str(ward.id), "bed_id": str(bed.id), "admission_reason": "Chest pain",
        },
        headers=headers(doctor_user),
    )
    assert response.status_code == 201, response.json()
    body = response.json()
    assert body["mrn"].startswith("SAL-")
    assert body["status"] == "admitted"
    assert body["bed_id"] == str(bed.id)


def test_admit_rejects_occupied_bed(client, ward, bed, doctor_user, admitted_patient):
    response = client.post(
        "/api/v1/patients",
        json={
            "full_name": "Another Patient", "date_of_birth": "1985-02-20", "sex": "male",
            "ward_id": str(ward.id), "bed_id": str(bed.id),
        },
        headers=headers(doctor_user),
    )
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "bed_occupied"


def test_admit_rejects_invalid_sex(client, ward, bed, doctor_user):
    response = client.post(
        "/api/v1/patients",
        json={
            "full_name": "Bad Sex Patient", "date_of_birth": "1985-02-20", "sex": "not-a-sex",
            "ward_id": str(ward.id), "bed_id": str(bed.id),
        },
        headers=headers(doctor_user),
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "invalid_sex"


def test_nurse_cannot_admit_in_another_role(client, ward, bed, patient_user):
    response = client.post(
        "/api/v1/patients",
        json={
            "full_name": "X", "date_of_birth": "1985-02-20", "sex": "male",
            "ward_id": str(ward.id), "bed_id": str(bed.id),
        },
        headers=headers(patient_user),
    )
    assert response.status_code == 403


def test_list_patients_scoped_to_staff_ward(client, admitted_patient, nurse_user):
    response = client.get("/api/v1/patients", headers=headers(nurse_user))
    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["id"] == str(admitted_patient.id)


def test_list_patients_search_by_mrn(client, admitted_patient, nurse_user):
    response = client.get(
        "/api/v1/patients", params={"q": admitted_patient.mrn}, headers=headers(nurse_user),
    )
    assert response.status_code == 200
    assert response.json()["total"] == 1


def test_discharge_frees_the_bed(client, admitted_patient, doctor_user, db_session):
    bed_id = admitted_patient.bed_id
    response = client.post(
        f"/api/v1/patients/{admitted_patient.id}/discharge", headers=headers(doctor_user),
    )
    assert response.status_code == 200
    assert response.json()["status"] == "discharged"
    assert response.json()["bed_id"] is None

    from app.modules.m08_dashboard.models.patient import Bed

    bed = db_session.get(Bed, bed_id)
    assert bed.is_occupied is False


def test_discharge_twice_is_409(client, admitted_patient, doctor_user):
    client.post(f"/api/v1/patients/{admitted_patient.id}/discharge", headers=headers(doctor_user))
    response = client.post(f"/api/v1/patients/{admitted_patient.id}/discharge", headers=headers(doctor_user))
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "already_discharged"


def test_nurse_cannot_discharge(client, admitted_patient, nurse_user):
    response = client.post(
        f"/api/v1/patients/{admitted_patient.id}/discharge", headers=headers(nurse_user),
    )
    assert response.status_code == 403


def test_list_ward_beds_free_filter(client, ward, bed, admitted_patient, doctor_user):
    response = client.get(
        f"/api/v1/wards/{ward.id}/beds", params={"free": "true"}, headers=headers(doctor_user),
    )
    assert response.status_code == 200
    labels = [b["label"] for b in response.json()]
    assert bed.label not in labels  # occupied by admitted_patient, so excluded


def test_list_ward_beds_all(client, ward, bed, doctor_user):
    response = client.get(f"/api/v1/wards/{ward.id}/beds", headers=headers(doctor_user))
    assert response.status_code == 200
    labels = [b["label"] for b in response.json()]
    assert bed.label in labels


def test_get_unknown_patient_is_404(client, doctor_user):
    response = client.get(f"/api/v1/patients/{random_uuid()}", headers=headers(doctor_user))
    assert response.status_code == 404
