"""Agent-drafted treatment plans, their steps, and doctor approval state.

Belongs to: Module 5 Multi-Agent Workflow.
"""


class TreatmentPlan:
    """TODO: SQLAlchemy model (inherit app.db.base.Base + TimestampMixin).

    Planned columns:
    - id: Mapped[int] primary key
    - patient_id: Mapped[int] foreign key -> m08_dashboard.Patient
    - agent_run_id: Mapped[int] foreign key -> AgentRun
    - status: Mapped[str] "pending" | "approved" | "edited" | "rejected"
    - summary: Mapped[str] doctor-facing advice text
    - approved_by_user_id: Mapped[int | None] foreign key -> m09_auth_rbac.User
    - approved_at: Mapped[datetime | None]
    """


class TreatmentStep:
    """TODO: SQLAlchemy model (inherit app.db.base.Base + TimestampMixin).

    Planned columns:
    - id: Mapped[int] primary key
    - treatment_plan_id: Mapped[int] foreign key -> TreatmentPlan
    - order: Mapped[int] step sequence
    - description: Mapped[str]
    - kind: Mapped[str] "medication" | "resource" | "monitoring"
    """
