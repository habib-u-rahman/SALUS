"""Tests for alert raising/grouping, the acknowledge -> escalate -> resolve
flow with role checks, the dashboard patient list and record, nurse
assignment, and the live WebSocket channel.

Belongs to: Module 8 Doctor & Nurse Dashboard.
"""

from datetime import UTC, datetime

import pytest
from starlette.websockets import WebSocketDisconnect

from app.modules.m08_dashboard.models.alert import Alert, AlertStatus
from app.modules.m09_auth_rbac.security import create_access_token
from tests.conftest import play_scenario
from tests.m01_data_intake.conftest import headers


def test_septic_course_raises_exactly_one_grouped_alert(db_session, make_patient):
    patient = make_patient()
    play_scenario(db_session, patient, "ali_raza_sepsis")
    alerts = db_session.query(Alert).filter(Alert.patient_id == patient.id).all()
    assert len(alerts) == 1
    alert = alerts[0]
    assert alert.occurrence_count > 1, "later high scores update the open alert"
    assert alert.severity.value == "critical"
    trace = alert.reasoning_trace
    assert trace["factors"] and trace["qsofa"]["criteria"] and trace["prediction_id"]


def test_stable_course_raises_no_alert(db_session, make_patient):
    patient = make_patient()
    play_scenario(db_session, patient, "stable_patient")
    assert db_session.query(Alert).filter(Alert.patient_id == patient.id).count() == 0


def test_nurse_acknowledges_and_escalates_doctor_resolves(client, db_session, make_user, make_patient, auth):
    nurse, doctor = make_user("nurse"), make_user("doctor")
    patient = make_patient(nurse=nurse)
    play_scenario(db_session, patient, "ali_raza_sepsis")
    alert = db_session.query(Alert).filter(Alert.patient_id == patient.id).one()

    listed = client.get("/api/v1/alerts", headers=auth(nurse)).json()
    assert [a["id"] for a in listed] == [str(alert.id)]

    ack = client.post(f"/api/v1/alerts/{alert.id}/acknowledge", headers=auth(nurse))
    assert ack.status_code == 200 and ack.json()["status"] == "acknowledged"
    assert ack.json()["acknowledged_by"] == nurse.full_name

    esc = client.post(f"/api/v1/alerts/{alert.id}/escalate", headers=auth(nurse), json={"note": "BP dropping"})
    assert esc.json()["status"] == "escalated"

    nurse_resolve = client.post(f"/api/v1/alerts/{alert.id}/resolve", headers=auth(nurse), json={"note": "done"})
    assert nurse_resolve.status_code == 403, "nurses never close a clinical decision"

    doctor_escalate = client.post(f"/api/v1/alerts/{alert.id}/escalate", headers=auth(doctor), json={})
    assert doctor_escalate.status_code == 403

    resolved = client.post(f"/api/v1/alerts/{alert.id}/resolve", headers=auth(doctor),
                           json={"note": "Blood cultures taken, antibiotics started"})
    assert resolved.status_code == 200 and resolved.json()["status"] == "resolved"

    detail = client.get(f"/api/v1/alerts/{alert.id}", headers=auth(doctor)).json()
    assert detail["reasoning_trace"]["model"]["name"]
    timeline = client.get(f"/api/v1/dashboard/patients/{patient.id}/timeline", headers=auth(doctor)).json()
    assert {"alert", "alert_acknowledged", "alert_escalated", "alert_resolved"} <= {e["type"] for e in timeline}


def test_quiet_period_after_resolution(db_session, make_patient):
    from app.modules.m02_sepsis_prediction.services.scoring import score_patient
    from app.modules.m08_dashboard.services.alerts import evaluate_prediction

    patient = make_patient()
    play_scenario(db_session, patient, "ali_raza_sepsis")
    alert = db_session.query(Alert).filter(Alert.patient_id == patient.id).one()
    alert.status, alert.resolved_at = AlertStatus.RESOLVED, datetime.now(UTC)
    db_session.flush()

    prediction, result = score_patient(db_session, patient)
    new_alert, created = evaluate_prediction(db_session, patient, prediction, result)
    assert new_alert is None and not created


def test_dashboard_list_ranked_by_risk_and_scoped(client, db_session, make_user, make_patient, auth,
                                                  db_session_ward_factory):
    nurse, doctor = make_user("nurse"), make_user("doctor")
    septic = make_patient(nurse=nurse)
    stable = make_patient()
    elsewhere = make_patient(ward_row=db_session_ward_factory())
    play_scenario(db_session, septic, "ali_raza_sepsis")
    play_scenario(db_session, stable, "stable_patient")

    doctor_list = client.get("/api/v1/dashboard/patients", headers=auth(doctor)).json()
    ids = [p["id"] for p in doctor_list]
    assert ids.index(str(septic.id)) < ids.index(str(stable.id)), "highest risk first"
    assert str(elsewhere.id) not in ids
    top = doctor_list[0]
    assert top["latest_risk"]["risk_score"] > 0.9 and top["open_alert"] is not None
    assert "heart_rate" in top["latest_vitals"]

    mine = client.get("/api/v1/dashboard/patients?mine=true", headers=auth(nurse)).json()
    assert [p["id"] for p in mine] == [str(septic.id)]
    assert mine[0]["assigned_to_me"] is True

    assert client.get("/api/v1/dashboard/patients", headers=auth(make_user("admin"))).status_code == 403


def test_doctor_assigns_nurse_from_another_ward(client, db_session, make_user, make_patient, auth,
                                                db_session_ward_factory):
    doctor = make_user("doctor")
    visiting_nurse = make_user("nurse", ward_row=db_session_ward_factory())
    patient = make_patient()
    assert client.get(f"/api/v1/dashboard/patients/{patient.id}", headers=auth(visiting_nurse)).status_code == 404

    response = client.put(f"/api/v1/dashboard/patients/{patient.id}/nurse", headers=auth(doctor),
                          json={"nurse_id": str(visiting_nurse.id)})
    assert response.status_code == 200, response.text
    assert response.json()["nurse"]["id"] == str(visiting_nurse.id)
    # The assignment now grants access, including Module 1's own routes.
    assert client.get(f"/api/v1/dashboard/patients/{patient.id}", headers=auth(visiting_nurse)).status_code == 200
    assert client.get(f"/api/v1/patients/{patient.id}", headers=auth(visiting_nurse)).status_code == 200


def test_doctors_for_patient_includes_the_attending_doctor_outside_the_ward(db_session, make_user, make_patient,
                                                                            db_session_ward_factory):
    """notify_alert_raised() emails doctors_for_patient() - it must reach
    the attending doctor even when they're not staffed in the patient's
    current ward, the same access rule visible_patients_query already
    grants for REST."""
    from app.modules.m08_dashboard.services.access import doctors_for_patient

    ward_doctor = make_user("doctor")
    attending = make_user("doctor", ward_row=db_session_ward_factory())
    patient = make_patient(doctor=attending)

    ids = {d.id for d in doctors_for_patient(db_session, patient)}
    assert ward_doctor.id in ids
    assert attending.id in ids


def test_patient_sees_own_record(client, make_user, make_patient, auth):
    portal_user = make_user("patient")
    patient = make_patient(user=portal_user)
    me = client.get("/api/v1/dashboard/me", headers=auth(portal_user))
    assert me.status_code == 200 and me.json()["id"] == str(patient.id)
    assert client.get(f"/api/v1/dashboard/patients/{patient.id}", headers=auth(portal_user)).status_code == 403


def test_fhir_export_is_a_bundle(client, live_scoring, admitted_patient, doctor_user):
    client.post(f"/api/v1/patients/{admitted_patient.id}/readings", headers=headers(doctor_user),
                json={"heart_rate": 80})
    bundle = client.get(f"/api/v1/dashboard/patients/{admitted_patient.id}/fhir", headers=headers(doctor_user)).json()
    assert bundle["resourceType"] == "Bundle"
    assert [e["resource"]["resourceType"] for e in bundle["entry"]] == ["Patient", "Observation"]


def test_websocket_requires_a_valid_token(client):
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect("/ws/dashboard?token=not-a-token") as ws:
            ws.receive_text()


def test_websocket_pushes_new_readings_to_the_ward_doctor(client, live_scoring, admitted_patient, doctor_user,
                                                         nurse_user):
    token, _ = create_access_token(str(doctor_user.id), "doctor")
    with client.websocket_connect(f"/ws/dashboard?token={token}") as ws:
        assert ws.receive_json()["type"] == "connected"
        client.post(f"/api/v1/patients/{admitted_patient.id}/readings", headers=headers(nurse_user),
                    json={"heart_rate": 84})
        seen = set()
        for _ in range(3):
            event = ws.receive_json()
            seen.add(event["type"])
            assert event["patient_id"] == str(admitted_patient.id)
            if "prediction.created" in seen:
                break
        assert {"observation.created", "prediction.created"} <= seen


def test_websocket_pushes_to_the_attending_doctor_outside_the_ward(client, live_scoring, db_session, make_user,
                                                                   make_patient, auth, db_session_ward_factory):
    """A doctor stays the attending for their patient even after a ward
    transfer - access.doctors_for_patient() already grants this for REST
    and email; the live WebSocket feed must honour it too (see
    websocket/auth.py and websocket/manager.py)."""
    doctor = make_user("doctor")
    nurse = make_user("nurse")
    other_ward = db_session_ward_factory()
    patient = make_patient(nurse=nurse, ward_row=other_ward, doctor=doctor)

    token, _ = create_access_token(str(doctor.id), "doctor")
    with client.websocket_connect(f"/ws/dashboard?token={token}") as ws:
        assert ws.receive_json()["type"] == "connected"
        client.post(f"/api/v1/patients/{patient.id}/readings", headers=auth(nurse), json={"heart_rate": 84})
        seen = set()
        for _ in range(3):
            event = ws.receive_json()
            seen.add(event["type"])
            assert event["patient_id"] == str(patient.id)
            if "prediction.created" in seen:
                break
        assert {"observation.created", "prediction.created"} <= seen
