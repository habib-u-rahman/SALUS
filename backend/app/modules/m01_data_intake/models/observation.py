"""Time-ordered vital signs and lab results recorded for a patient.

Belongs to: Module 1 Data Intake.
"""


class Observation:
    """TODO: SQLAlchemy model (inherit app.db.base.Base + TimestampMixin).

    Planned columns:
    - id: Mapped[int] primary key
    - patient_id: Mapped[int] foreign key -> m08_dashboard.Patient
    - code: Mapped[str] LOINC code (see m01_data_intake/fhir/loinc_codes.py)
    - value: Mapped[float]
    - unit: Mapped[str]
    - recorded_at: Mapped[datetime] when the reading was taken
    - source: Mapped[str] "generator" | "manual" | "device"
    - fhir_raw: Mapped[dict] JSON, the original FHIR Observation resource
    """
