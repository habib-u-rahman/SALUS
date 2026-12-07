"""Reads/writes admin-editable Setting rows (e.g. the sepsis alert
threshold), so the rest of the backend never hard-codes a value that an
administrator should be able to change at runtime.

Belongs to: Module 10 Admin Panel.
"""


def get_setting(key: str, default: str | None = None) -> str | None:
    """TODO: look up Setting by key, falling back to default if missing."""


def set_setting(key: str, value: str, updated_by_user_id: int) -> None:
    """TODO: upsert Setting and write an AuditLog entry."""


def get_sepsis_alert_threshold() -> float:
    """TODO: read the "sepsis_alert_threshold" setting, falling back to
    settings.SEPSIS_ALERT_THRESHOLD when no admin override exists."""
