"""Tests for the admin control panel: runtime settings, overview and
system health, and the audit log.

Belongs to: Module 10 Admin Panel.
"""

from tests.m01_data_intake.conftest import headers


def test_admin_changes_alert_threshold_and_it_is_audited(client, make_user, auth):
    admin = make_user("admin")
    settings = client.get("/api/v1/admin/settings", headers=auth(admin)).json()
    assert {"sepsis_alert_threshold", "alert_repeat_minutes", "generator_default_speed"} <= {s["key"] for s in settings}

    updated = client.put("/api/v1/admin/settings/sepsis_alert_threshold", headers=auth(admin), json={"value": 0.6})
    assert updated.status_code == 200 and updated.json()["value"] == 0.6
    assert updated.json()["updated_by"] == admin.full_name

    too_low = client.put("/api/v1/admin/settings/sepsis_alert_threshold", headers=auth(admin), json={"value": 0.1})
    assert too_low.status_code == 422

    unknown = client.put("/api/v1/admin/settings/jwt_secret", headers=auth(admin), json={"value": 1})
    assert unknown.status_code == 404

    log = client.get("/api/v1/admin/audit-logs?action=setting", headers=auth(admin)).json()
    assert log["items"][0]["action"] == "setting.updated"
    assert log["items"][0]["details"]["new"] == 0.6


def test_threshold_change_takes_effect_without_restart(client, db_session, live_scoring, make_user,
                                                       admitted_patient, doctor_user):
    from app.modules.m08_dashboard.models.alert import Alert

    admin = make_user("admin")
    client.put("/api/v1/admin/settings/sepsis_alert_threshold", headers=headers(admin), json={"value": 0.3})
    # Moderately abnormal readings: below the default 75% threshold, above 30%.
    client.post(f"/api/v1/patients/{admitted_patient.id}/labs", headers=headers(doctor_user), json={"results": [
        {"name": "lactate", "value": 2.4, "unit": "mmol/L"}, {"name": "wbc", "value": 13.5, "unit": "10*3/uL"}]})
    response = client.post(f"/api/v1/patients/{admitted_patient.id}/readings", headers=headers(doctor_user), json={
        "heart_rate": 112, "systolic_bp": 108, "diastolic_bp": 70, "temperature": 38.3,
        "respiratory_rate": 21, "spo2": 95, "consciousness": "alert",
    })
    assert response.status_code == 200, response.text
    alert = db_session.query(Alert).filter(Alert.patient_id == admitted_patient.id).one()
    assert 0.3 <= alert.risk_score < 0.75
    assert alert.threshold == 0.3


def test_overview_reports_health(client, make_user, auth):
    admin = make_user("admin")
    body = client.get("/api/v1/admin/overview", headers=auth(admin)).json()
    assert body["health"]["database"] == "ok"
    assert body["health"]["model"]["name"] in ("salus_ews", "lstm")
    assert {"open", "raised", "acknowledged", "escalated"} <= set(body["alerts"])
    assert "generator_runs_running" in body["data"]


def test_non_admins_cannot_use_admin_panel(client, make_user, auth):
    for role in ("doctor", "nurse", "patient"):
        h = auth(make_user(role))
        assert client.get("/api/v1/admin/settings", headers=h).status_code == 403
        assert client.get("/api/v1/admin/overview", headers=h).status_code == 403
