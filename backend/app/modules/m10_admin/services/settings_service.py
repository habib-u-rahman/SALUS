"""Reads/writes admin-editable Setting rows (e.g. the sepsis alert
threshold, the hospital email domains used by Module 9's automatic staff
checks), so the rest of the backend never hard-codes a value that an
administrator should be able to change at runtime.

Belongs to: Module 10 Admin Panel.
"""

import uuid

from sqlalchemy.orm import Session

from app.core.config import settings
from app.modules.m10_admin.models.setting import Setting

SEPSIS_ALERT_THRESHOLD_KEY = "sepsis_alert_threshold"
HOSPITAL_EMAIL_DOMAINS_KEY = "hospital_email_domains"


def get_setting(db: Session, key: str, default=None):
    """Look up Setting by key, falling back to default if missing."""
    row = db.query(Setting).filter(Setting.key == key).one_or_none()
    return row.value if row is not None else default


def set_setting(
    db: Session, key: str, value, updated_by_user_id: uuid.UUID | None, description: str | None = None
) -> Setting:
    """Upsert a Setting row. Callers that need an audit trail write their
    own AuditLog entry (see m10_admin/services/audit.py) alongside this."""
    row = db.query(Setting).filter(Setting.key == key).one_or_none()
    if row is None:
        row = Setting(key=key, value=value, description=description, updated_by=updated_by_user_id)
        db.add(row)
    else:
        row.value = value
        row.updated_by = updated_by_user_id
        if description is not None:
            row.description = description
    db.flush()
    return row


def get_sepsis_alert_threshold(db: Session) -> float:
    """Read the "sepsis_alert_threshold" setting, falling back to
    settings.SEPSIS_ALERT_THRESHOLD when no admin override exists."""
    return get_setting(db, SEPSIS_ALERT_THRESHOLD_KEY, settings.SEPSIS_ALERT_THRESHOLD)


def get_hospital_email_domains(db: Session) -> list[str]:
    """Domains that count as a "hospital email" for the Module 9 staff
    registration automatic check, falling back to the seeded default."""
    return get_setting(db, HOSPITAL_EMAIL_DOMAINS_KEY, ["salus-hospital.pk"])
