"""Family invite/accept/decline/remove, dependent age rule, and the
family home shape.

Belongs to: Module 7 Patient Portal.
"""

from datetime import date

from app.modules.m07_patient_portal.models.family_link import FamilyLink, FamilyLinkStatus
from app.modules.m07_patient_portal.models.notification import Notification, NotificationKind
from tests.m01_data_intake.conftest import headers
from tests.m07_patient_portal.conftest import active_family_link


def _years_ago(years: int) -> date:
    today = date.today()
    return today.replace(year=today.year - years)


def test_invite_unknown_contact_is_still_generic_success(client, owner_user):
    response = client.post(
        "/api/v1/portal/family/invites",
        json={"contact": "nobody-like-this@example.com", "relationship": "father"},
        headers=headers(owner_user),
    )
    assert response.status_code == 200
    assert "If that contact has a SALUS account" in response.json()["message"]


def test_invite_known_contact_creates_invited_link_and_notification(client, owner_user, family_user, db_session):
    response = client.post(
        "/api/v1/portal/family/invites",
        json={"contact": family_user.email, "relationship": "father"},
        headers=headers(owner_user),
    )
    assert response.status_code == 200

    link = db_session.query(FamilyLink).filter_by(owner_user_id=owner_user.id).one()
    assert link.status == FamilyLinkStatus.INVITED
    notification = (
        db_session.query(Notification)
        .filter_by(user_id=family_user.id, kind=NotificationKind.FAMILY_INVITE)
        .one()
    )
    assert notification.data["link_id"] == str(link.id)


def test_cannot_invite_self(client, owner_user):
    response = client.post(
        "/api/v1/portal/family/invites",
        json={"contact": owner_user.email, "relationship": "father"},
        headers=headers(owner_user),
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "cannot_invite_self"


def test_accept_invite(client, owner_user, family_user, db_session):
    client.post(
        "/api/v1/portal/family/invites",
        json={"contact": family_user.email, "relationship": "father"},
        headers=headers(owner_user),
    )
    link = db_session.query(FamilyLink).filter_by(owner_user_id=owner_user.id).one()
    notification = db_session.query(Notification).filter_by(user_id=family_user.id).one()
    token = notification.data["token"]

    response = client.post(f"/api/v1/portal/family/invites/{token}/accept", headers=headers(family_user))
    assert response.status_code == 200
    db_session.refresh(link)
    assert link.status == FamilyLinkStatus.ACTIVE


def test_decline_invite(client, owner_user, family_user, db_session):
    client.post(
        "/api/v1/portal/family/invites",
        json={"contact": family_user.email, "relationship": "father"},
        headers=headers(owner_user),
    )
    link = db_session.query(FamilyLink).filter_by(owner_user_id=owner_user.id).one()
    notification = db_session.query(Notification).filter_by(user_id=family_user.id).one()
    token = notification.data["token"]

    response = client.post(f"/api/v1/portal/family/invites/{token}/decline", headers=headers(family_user))
    assert response.status_code == 200
    db_session.refresh(link)
    assert link.status == FamilyLinkStatus.DECLINED


def test_remove_link_by_owner(client, owner_user, family_user, owner_patient, db_session):
    link = active_family_link(db_session, owner=family_user, patient=owner_patient)
    response = client.delete(f"/api/v1/portal/family/links/{link.id}", headers=headers(family_user))
    assert response.status_code == 200
    db_session.refresh(link)
    assert link.status == FamilyLinkStatus.REMOVED


def test_add_dependent_under_18(client, owner_user):
    response = client.post(
        "/api/v1/portal/family/dependents",
        json={
            "full_name": "Hira Khan", "date_of_birth": _years_ago(9).isoformat(),
            "sex": "female", "relationship": "daughter",
        },
        headers=headers(owner_user),
    )
    assert response.status_code == 201, response.json()
    body = response.json()
    assert body["is_dependent"] is True
    assert body["age_years"] == 9


def test_add_dependent_rejects_adult(client, owner_user):
    response = client.post(
        "/api/v1/portal/family/dependents",
        json={
            "full_name": "Not A Child", "date_of_birth": _years_ago(20).isoformat(),
            "sex": "female", "relationship": "daughter",
        },
        headers=headers(owner_user),
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "not_a_dependent"


def test_family_home_shape(client, owner_user):
    client.post(
        "/api/v1/portal/family/dependents",
        json={
            "full_name": "Hira Khan", "date_of_birth": _years_ago(9).isoformat(),
            "sex": "female", "relationship": "daughter",
        },
        headers=headers(owner_user),
    )
    response = client.get("/api/v1/portal/family", headers=headers(owner_user))
    assert response.status_code == 200
    body = response.json()
    assert len(body["cared_for"]) == 1
    assert body["cared_for"][0]["full_name"] == "Hira Khan"
