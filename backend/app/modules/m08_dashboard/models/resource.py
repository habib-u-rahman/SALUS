"""ICU beds, equipment, and their reservations.

Belongs to: Module 8 Doctor & Nurse Dashboard.
"""


class Resource:
    """TODO: SQLAlchemy model (inherit app.db.base.Base + TimestampMixin).

    Planned columns:
    - id: Mapped[int] primary key
    - kind: Mapped[str] "icu_bed" | "infusion_pump" | ...
    - ward_id: Mapped[int | None] foreign key -> Ward
    - status: Mapped[str] "available" | "reserved" | "in_use"
    """


class ResourceReservation:
    """TODO: SQLAlchemy model (inherit app.db.base.Base + TimestampMixin).

    Planned columns:
    - id: Mapped[int] primary key
    - resource_id: Mapped[int] foreign key -> Resource
    - patient_id: Mapped[int] foreign key -> Patient
    - treatment_plan_id: Mapped[int | None] foreign key -> m05_agents_workflow.TreatmentPlan
    - reserved_at: Mapped[datetime]
    - released_at: Mapped[datetime | None]
    """
