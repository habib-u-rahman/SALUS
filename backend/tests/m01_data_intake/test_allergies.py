"""GET/POST /patients/{id}/allergies, PATCH /allergies/{id}.

Belongs to: Module 1 Data Intake.
"""

from tests.m01_data_intake.conftest import headers


def test_add_and_list_allergy(client, admitted_patient, nurse_user):
    create = client.post(
        f"/api/v1/patients/{admitted_patient.id}/allergies",
        json={"substance": "penicillin", "reaction": "rash", "severity": "moderate"},
        headers=headers(nurse_user),
    )
    assert create.status_code == 201, create.json()
    assert create.json()["substance"] == "penicillin"
    assert create.json()["status"] == "active"

    listed = client.get(
        f"/api/v1/patients/{admitted_patient.id}/allergies", headers=headers(nurse_user),
    )
    assert listed.status_code == 200
    assert len(listed.json()) == 1


def test_update_allergy_status(client, admitted_patient, nurse_user):
    create = client.post(
        f"/api/v1/patients/{admitted_patient.id}/allergies",
        json={"substance": "latex"}, headers=headers(nurse_user),
    )
    allergy_id = create.json()["id"]

    update = client.patch(
        f"/api/v1/allergies/{allergy_id}", json={"status": "resolved"}, headers=headers(nurse_user),
    )
    assert update.status_code == 200
    assert update.json()["status"] == "resolved"


def test_patient_cannot_add_allergy(client, admitted_patient, patient_user, db_session):
    admitted_patient.user_id = patient_user.id
    db_session.flush()
    response = client.post(
        f"/api/v1/patients/{admitted_patient.id}/allergies",
        json={"substance": "penicillin"}, headers=headers(patient_user),
    )
    assert response.status_code == 403
