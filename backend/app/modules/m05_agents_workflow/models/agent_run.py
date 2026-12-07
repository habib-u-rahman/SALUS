"""One row per LangGraph workflow run for a patient case, with its steps
forming the reasoning trace shown on every alert (which agent ran, in
what order, with what input/output).

Belongs to: Module 5 Multi-Agent Workflow.
"""


class AgentRun:
    """TODO: SQLAlchemy model (inherit app.db.base.Base + TimestampMixin).

    Planned columns:
    - id: Mapped[int] primary key
    - patient_id: Mapped[int] foreign key -> m08_dashboard.Patient
    - triggered_by_prediction_id: Mapped[int | None] foreign key -> m02_sepsis_prediction.Prediction
    - status: Mapped[str] "running" | "completed" | "failed"
    - started_at: Mapped[datetime]
    - finished_at: Mapped[datetime | None]
    """


class AgentStep:
    """TODO: SQLAlchemy model (inherit app.db.base.Base + TimestampMixin).

    Planned columns (the reasoning trace, in order):
    - id: Mapped[int] primary key
    - agent_run_id: Mapped[int] foreign key -> AgentRun
    - agent_name: Mapped[str] e.g. "risk_bridge", "interaction_checker"
    - order: Mapped[int]
    - input_summary: Mapped[dict] JSON
    - output_summary: Mapped[dict] JSON
    - retried: Mapped[bool] default False
    - ran_at: Mapped[datetime]
    """
