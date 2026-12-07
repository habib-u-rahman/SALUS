"""Plain-language explanation of an alert/treatment plan written for the
patient (English and Urdu), produced by the Patient Explainer agent.

Belongs to: Module 5 Multi-Agent Workflow.
"""


class PatientExplanation:
    """TODO: SQLAlchemy model (inherit app.db.base.Base + TimestampMixin).

    Planned columns:
    - id: Mapped[int] primary key
    - agent_run_id: Mapped[int] foreign key -> AgentRun
    - patient_id: Mapped[int] foreign key -> m08_dashboard.Patient
    - text_en: Mapped[str]
    - text_ur: Mapped[str]
    - reference_record_ids: Mapped[dict] JSON, records this explanation cites
    """
