"""POST/GET/PATCH medicines, doctor-prescribed protection, brand search.

Belongs to: Module 7 Patient Portal.
"""

from app.modules.m04_riskbridge.models.medication import (
    Medication,
    MedicationFrequency,
    MedicationTiming,
    PrescriberType,
)
from tests.m01_data_intake.conftest import headers, random_uuid
from tests.m07_patient_portal.conftest import add_medicine

MANUAL_MEDICINE = {
    "brand_name": "Panadol", "generic_name": "paracetamol", "strength": "500 mg", "form": "tablet",
    "dose_text": "1 tablet", "frequency": "once_daily", "timing": "any", "prescriber_type": "self",
}


def test_add_manual_medicine(client, owner_user, owner_patient):
    response = client.post("/api/v1/portal/medicines", json=MANUAL_MEDICINE, headers=headers(owner_user))
    assert response.status_code == 201, response.json()
    body = response.json()
    assert body["brand_name"] == "Panadol"
    assert body["can_edit"] is True
    assert body["current_safety"] == "safe"


def test_add_doctor_prescribed_medicine_requires_doctor_id(client, owner_user):
    payload = {**MANUAL_MEDICINE, "prescriber_type": "salus_doctor"}
    response = client.post("/api/v1/portal/medicines", json=payload, headers=headers(owner_user))
    assert response.status_code == 422


def test_list_medicines_row_shape(client, owner_user, owner_patient, db_session):
    add_medicine(
        db_session, owner_patient, owner_user, brand_name="Glucophage", generic_name="metformin",
        strength="500 mg", dose_text="1 tablet", frequency=MedicationFrequency.TWICE_DAILY,
        timing=MedicationTiming.WITH_MEAL,
    )
    response = client.get("/api/v1/portal/medicines", headers=headers(owner_user))
    assert response.status_code == 200
    row = response.json()[0]
    assert row["display_name"] == "Metformin 500 mg tablet"
    assert row["how_often"] == "Twice daily, with meals"
    assert row["prescribed_by"] == "Added by me"


def test_prn_how_often_text(client, owner_user, owner_patient, db_session):
    add_medicine(
        db_session, owner_patient, owner_user, brand_name="Brufen", generic_name="ibuprofen",
        frequency=MedicationFrequency.WHEN_NEEDED,
    )
    medication = (
        db_session.query(Medication)
        .filter_by(brand_name="Brufen", patient_id=owner_patient.id)
        .one()
    )
    medication.frequency_note = "for pain"
    db_session.flush()
    response = client.get("/api/v1/portal/medicines", headers=headers(owner_user))
    row = next(r for r in response.json() if r["brand_name"] == "Brufen")
    assert row["how_often"] == "When needed for pain"


def test_update_self_added_medicine(client, owner_user, owner_patient, db_session):
    medication = add_medicine(db_session, owner_patient, owner_user)
    response = client.patch(
        f"/api/v1/portal/medicines/{medication.id}", json={"dose_text": "2 tablets"}, headers=headers(owner_user),
    )
    assert response.status_code == 200
    assert response.json()["dose_text"] == "2 tablets"


def test_cannot_update_doctor_prescribed_medicine(client, owner_user, owner_patient, doctor_user, db_session):
    medication = add_medicine(
        db_session, owner_patient, owner_user, prescriber_type=PrescriberType.SALUS_DOCTOR,
        prescriber_user_id=doctor_user.id,
    )
    response = client.patch(
        f"/api/v1/portal/medicines/{medication.id}", json={"dose_text": "2 tablets"}, headers=headers(owner_user),
    )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "ask_your_doctor"


def test_stop_medicine(client, owner_user, owner_patient, db_session):
    medication = add_medicine(db_session, owner_patient, owner_user)
    response = client.post(
        f"/api/v1/portal/medicines/{medication.id}/stop", json={"reason": "finished course"},
        headers=headers(owner_user),
    )
    assert response.status_code == 200
    assert response.json()["status"] == "stopped"


def test_stop_twice_is_409(client, owner_user, owner_patient, db_session):
    medication = add_medicine(db_session, owner_patient, owner_user)
    client.post(f"/api/v1/portal/medicines/{medication.id}/stop", json={}, headers=headers(owner_user))
    response = client.post(f"/api/v1/portal/medicines/{medication.id}/stop", json={}, headers=headers(owner_user))
    assert response.status_code == 409


def test_medicine_search_brand_and_typo(client, owner_user):
    response = client.get("/api/v1/portal/medicine-search", params={"q": "panadoll"}, headers=headers(owner_user))
    assert response.status_code == 200
    assert any(r["brand_name"] == "Panadol" for r in response.json())


def test_options(client, owner_user):
    response = client.get("/api/v1/portal/options", headers=headers(owner_user))
    assert response.status_code == 200
    body = response.json()
    assert "tablet" in body["forms"]
    assert "once_daily" in body["frequencies"]
    assert "father" in body["relationships"]


def test_get_unknown_medicine_is_404(client, owner_user):
    response = client.get(f"/api/v1/portal/medicines/{random_uuid()}", headers=headers(owner_user))
    assert response.status_code == 404


def test_staff_cannot_use_portal(client, doctor_user, owner_patient):
    response = client.get("/api/v1/portal/medicines", headers=headers(doctor_user))
    assert response.status_code == 403


def test_list_prescribers(client, owner_user, owner_patient, doctor_user, db_session):
    add_medicine(
        db_session, owner_patient, owner_user, prescriber_type=PrescriberType.SALUS_DOCTOR,
        prescriber_user_id=doctor_user.id,
    )
    response = client.get("/api/v1/portal/prescribers", headers=headers(owner_user))
    assert response.status_code == 200
    prescribers = response.json()
    assert len(prescribers) == 1
    assert prescribers[0]["user_id"] == str(doctor_user.id)
    assert prescribers[0]["full_name"] == doctor_user.full_name
