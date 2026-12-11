"""Portal access rules: own, family read, dependent write, removed link
403, staff 403.

Belongs to: Module 7 Patient Portal.
"""

from datetime import date

from app.modules.m07_patient_portal.models.family_link import FamilyLinkStatus
from app.modules.m08_dashboard.services.patients import add_dependent as create_dependent_patient
from tests.m01_data_intake.conftest import headers
from tests.m07_patient_portal.conftest import active_family_link, add_medicine


def test_owner_can_read_and_write_own_medicines(client, owner_user, owner_patient, db_session):
    medication = add_medicine(db_session, owner_patient, owner_user)
    response = client.patch(
        f"/api/v1/portal/medicines/{medication.id}", json={"notes": "take with water"},
        headers=headers(owner_user),
    )
    assert response.status_code == 200


def test_family_member_can_read_with_active_link(client, owner_user, owner_patient, family_user, db_session):
    add_medicine(db_session, owner_patient, owner_user)
    active_family_link(db_session, owner=family_user, patient=owner_patient)
    response = client.get(f"/api/v1/portal/patients/{owner_patient.id}/medicines", headers=headers(family_user))
    assert response.status_code == 200
    assert len(response.json()) == 1


def test_family_member_cannot_write_a_real_accounts_medicines(
    client, owner_user, owner_patient, family_user, db_session,
):
    medication = add_medicine(db_session, owner_patient, owner_user)
    active_family_link(db_session, owner=family_user, patient=owner_patient)
    response = client.patch(
        f"/api/v1/portal/medicines/{medication.id}", json={"notes": "x"}, headers=headers(family_user),
    )
    assert response.status_code == 403


def test_family_member_without_link_is_forbidden(client, owner_user, owner_patient, family_user, db_session):
    add_medicine(db_session, owner_patient, owner_user)
    response = client.get(f"/api/v1/portal/patients/{owner_patient.id}/medicines", headers=headers(family_user))
    assert response.status_code == 403


def test_removed_link_is_forbidden(client, owner_user, owner_patient, family_user, db_session):
    link = active_family_link(db_session, owner=family_user, patient=owner_patient)
    link.status = FamilyLinkStatus.REMOVED
    db_session.flush()
    response = client.get(f"/api/v1/portal/patients/{owner_patient.id}/medicines", headers=headers(family_user))
    assert response.status_code == 403


def test_owner_can_write_a_dependents_medicines(client, owner_user, db_session):
    dependent = create_dependent_patient(db_session, full_name="Hira Khan", date_of_birth=date(2016, 5, 1), sex="female")
    active_family_link(db_session, owner=owner_user, patient=dependent)
    medication = add_medicine(db_session, dependent, owner_user)
    response = client.patch(
        f"/api/v1/portal/medicines/{medication.id}", json={"notes": "ok"}, headers=headers(owner_user),
    )
    assert response.status_code == 200


def test_staff_gets_403_on_portal_routes(client, doctor_user, owner_patient):
    response = client.get(f"/api/v1/portal/patients/{owner_patient.id}/medicines", headers=headers(doctor_user))
    assert response.status_code == 403


def test_portal_patient_auto_created_on_first_use(client, owner_user):
    response = client.get("/api/v1/portal/medicines", headers=headers(owner_user))
    assert response.status_code == 200
    assert response.json() == []
