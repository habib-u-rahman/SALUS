"""Home endpoint shape (Figma 09): greeting, today's doses, warnings
summary, medicines grouped by prescriber, unread notifications.

Belongs to: Module 7 Patient Portal.
"""

from app.modules.m04_riskbridge.services.safety_check import recheck_patient_medicines
from app.modules.m07_patient_portal.models.notification import Notification, NotificationKind
from tests.m01_data_intake.conftest import headers
from tests.m07_patient_portal.conftest import add_medicine


def test_home_counts_medicines_and_prescriber_groups(client, owner_user, owner_patient, db_session):
    add_medicine(db_session, owner_patient, owner_user, brand_name="Panadol", generic_name="paracetamol")
    add_medicine(db_session, owner_patient, owner_user, brand_name="Glucophage", generic_name="metformin")

    response = client.get("/api/v1/portal/home", headers=headers(owner_user))

    assert response.status_code == 200
    body = response.json()
    assert body["medicines_total"] == 2
    assert body["prescriber_groups"] == [{"label": "Added by me", "count": 2}]
    assert body["greeting"] in ("Good morning", "Good afternoon", "Good evening")


def test_home_reflects_open_warning(client, owner_user, owner_patient, db_session):
    add_medicine(db_session, owner_patient, owner_user, brand_name="Brufen", generic_name="ibuprofen")
    add_medicine(db_session, owner_patient, owner_user, brand_name="Disprin", generic_name="aspirin")
    recheck_patient_medicines(db_session, owner_patient.id)

    response = client.get("/api/v1/portal/home", headers=headers(owner_user))

    body = response.json()
    assert body["open_warnings_count"] == 1
    assert body["top_warning_title"] is not None


def test_home_unread_notifications_count(client, owner_user, db_session):
    db_session.add(Notification(user_id=owner_user.id, kind=NotificationKind.WARNING_NEW, title="x", body="y"))
    db_session.flush()

    response = client.get("/api/v1/portal/home", headers=headers(owner_user))

    assert response.json()["unread_notifications"] == 1
