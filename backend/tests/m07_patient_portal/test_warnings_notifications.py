"""Warning list/acknowledge and notification list/read endpoints.

Belongs to: Module 7 Patient Portal.
"""

from app.modules.m04_riskbridge.services.safety_check import recheck_patient_medicines
from app.modules.m07_patient_portal.models.notification import Notification, NotificationKind
from tests.m01_data_intake.conftest import headers
from tests.m07_patient_portal.conftest import add_medicine


def test_list_and_acknowledge_warning(client, owner_user, owner_patient, db_session):
    add_medicine(db_session, owner_patient, owner_user, brand_name="Brufen", generic_name="ibuprofen")
    add_medicine(db_session, owner_patient, owner_user, brand_name="Disprin", generic_name="aspirin")
    recheck_patient_medicines(db_session, owner_patient.id)

    response = client.get("/api/v1/portal/warnings", headers=headers(owner_user))
    assert response.status_code == 200
    warnings = response.json()
    assert len(warnings) == 1
    warning_id = warnings[0]["id"]
    assert warnings[0]["medicine_a"]["brand_name"] in ("Brufen", "Disprin")

    response = client.post(f"/api/v1/portal/warnings/{warning_id}/acknowledge", headers=headers(owner_user))
    assert response.status_code == 200
    assert response.json()["status"] == "acknowledged"

    response = client.get("/api/v1/portal/warnings", headers=headers(owner_user))
    assert response.json() == []  # default filter is status=open


def test_list_notifications_unread_filter_and_mark_read(client, owner_user, db_session):
    db_session.add(Notification(user_id=owner_user.id, kind=NotificationKind.WARNING_NEW, title="x", body="y"))
    db_session.flush()

    response = client.get("/api/v1/portal/notifications", params={"unread": True}, headers=headers(owner_user))
    assert response.status_code == 200
    notifications = response.json()
    assert len(notifications) == 1
    notification_id = notifications[0]["id"]

    response = client.post(f"/api/v1/portal/notifications/{notification_id}/read", headers=headers(owner_user))
    assert response.status_code == 200
    assert response.json()["read_at"] is not None

    response = client.get("/api/v1/portal/notifications", params={"unread": True}, headers=headers(owner_user))
    assert response.json() == []


def test_mark_all_read(client, owner_user, db_session):
    db_session.add(Notification(user_id=owner_user.id, kind=NotificationKind.WARNING_NEW, title="a", body="b"))
    db_session.add(Notification(user_id=owner_user.id, kind=NotificationKind.WARNING_NEW, title="c", body="d"))
    db_session.flush()

    response = client.post("/api/v1/portal/notifications/read-all", headers=headers(owner_user))
    assert response.status_code == 200
    assert response.json()["marked_read"] == 2

    response = client.get("/api/v1/portal/notifications", params={"unread": True}, headers=headers(owner_user))
    assert response.json() == []
