"""Admin-editable system settings such as the alert threshold and which external data sources are enabled.

Belongs to: Module 10 Admin Panel.
"""


class Setting:
    """TODO: SQLAlchemy model (inherit app.db.base.Base + TimestampMixin).

    Planned columns (key/value store so admins can change behaviour
    without a deployment):
    - id: Mapped[int] primary key
    - key: Mapped[str] unique, e.g. "sepsis_alert_threshold"
    - value: Mapped[str] stored as text, parsed by the reading service
    - updated_by_user_id: Mapped[int | None] foreign key -> m09_auth_rbac.User
    """
