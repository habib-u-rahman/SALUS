"""Nurse task list generated from an approved treatment plan (e.g. "prepare
an infusion pump", "move patient to reserved ICU bed").

Belongs to: Module 8 Doctor & Nurse Dashboard.
"""


class Task:
    """TODO: SQLAlchemy model (inherit app.db.base.Base + TimestampMixin).

    Planned columns:
    - id: Mapped[int] primary key
    - patient_id: Mapped[int] foreign key -> Patient
    - treatment_plan_id: Mapped[int | None] foreign key -> m05_agents_workflow.TreatmentPlan
    - assigned_to_user_id: Mapped[int] foreign key -> m09_auth_rbac.User (a nurse)
    - description: Mapped[str]
    - status: Mapped[str] "open" | "done"
    - completed_at: Mapped[datetime | None]
    """
