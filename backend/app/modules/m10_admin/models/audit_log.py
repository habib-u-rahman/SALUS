"""Record of every login and other important action for auditing.

Belongs to: Module 10 Admin Panel.
"""


class AuditLog:
    """TODO: SQLAlchemy model (inherit app.db.base.Base + TimestampMixin).

    Planned columns:
    - id: Mapped[int] primary key
    - user_id: Mapped[int | None] foreign key -> m09_auth_rbac.User (null for system actions)
    - action: Mapped[str] e.g. "login", "plan_approved", "account_approved"
    - target_type: Mapped[str | None] e.g. "treatment_plan", "user"
    - target_id: Mapped[int | None]
    - detail: Mapped[dict] JSON, extra context
    - occurred_at: Mapped[datetime]
    """
