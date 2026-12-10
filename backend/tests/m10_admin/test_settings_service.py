"""Tests for the admin-editable Setting key/value store.

Belongs to: Module 10 Admin Panel.
"""

from app.modules.m10_admin.services import settings_service


def test_get_setting_falls_back_to_default(db_session):
    assert settings_service.get_setting(db_session, "does-not-exist", default="fallback") == "fallback"


def test_set_and_get_setting_round_trips(db_session):
    settings_service.set_setting(db_session, "custom_key", {"a": 1}, updated_by_user_id=None)
    assert settings_service.get_setting(db_session, "custom_key") == {"a": 1}

    settings_service.set_setting(db_session, "custom_key", {"a": 2}, updated_by_user_id=None)
    assert settings_service.get_setting(db_session, "custom_key") == {"a": 2}


def test_get_sepsis_alert_threshold_defaults_to_settings_value(db_session):
    from app.core.config import settings

    assert settings_service.get_sepsis_alert_threshold(db_session) == settings.SEPSIS_ALERT_THRESHOLD


def test_get_hospital_email_domains_defaults_and_overrides(db_session):
    assert settings_service.get_hospital_email_domains(db_session) == ["salus-hospital.pk"]

    settings_service.set_setting(
        db_session, settings_service.HOSPITAL_EMAIL_DOMAINS_KEY, ["example-hospital.pk"], updated_by_user_id=None
    )
    assert settings_service.get_hospital_email_domains(db_session) == ["example-hospital.pk"]
