"""A patient's known drug/substance allergies.

Design choice: allergies get their own model here in m01_data_intake
rather than extra columns on m08_dashboard.Patient. Allergies arrive the
same way vitals/labs/prescriptions do - as a discrete, timestamped FHIR
AllergyIntolerance resource via intake, not as part of the patient's
demographic record - and m04_riskbridge's interaction checking and
m05_agents_workflow's Interaction Checker agent both need the full
allergy history (including resolved/inactive entries), not just a
"current allergies" field on Patient. Keeping it here also matches how
Observation (this module) already represents everything that comes in
as a FHIR resource over time, instead of mutating Patient in place.

Belongs to: Module 1 Data Intake.
"""


class PatientAllergy:
    """TODO: SQLAlchemy model (inherit app.db.base.Base + TimestampMixin).

    Planned columns:
    - id: Mapped[int] primary key
    - patient_id: Mapped[int] foreign key -> m08_dashboard.Patient
    - substance: Mapped[str] e.g. "penicillin"
    - reaction: Mapped[str | None] e.g. "rash", "anaphylaxis"
    - severity: Mapped[str | None] "mild" | "moderate" | "severe"
    - status: Mapped[str] "active" | "resolved"
    - recorded_at: Mapped[datetime]
    - fhir_raw: Mapped[dict] JSON, the original FHIR AllergyIntolerance resource
    """
