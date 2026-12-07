"""Alerts raised by the system, their reasoning trace, and their acknowledge/escalate status.

Belongs to: Module 8 Doctor & Nurse Dashboard.
"""


class Alert:
    """TODO: SQLAlchemy model (inherit app.db.base.Base + TimestampMixin).

    Planned columns:
    - id: Mapped[int] primary key
    - patient_id: Mapped[int] foreign key -> Patient
    - prediction_id: Mapped[int | None] foreign key -> m02_sepsis_prediction.Prediction
    - severity: Mapped[str] "info" | "warning" | "critical"
    - reasoning_trace: Mapped[dict] JSON, which readings/predictions/medicines led here
    - status: Mapped[str] "new" | "acknowledged" | "escalated" | "resolved"
    - acknowledged_by_user_id: Mapped[int | None] foreign key -> m09_auth_rbac.User
    - acknowledged_at: Mapped[datetime | None]
    - raised_at: Mapped[datetime]
    """
