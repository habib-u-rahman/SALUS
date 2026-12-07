"""A patient's active medicines and the history of their RiskBridge safety rating.

Belongs to: Module 4 RiskBridge.
"""


class Medication:
    """TODO: SQLAlchemy model (inherit app.db.base.Base + TimestampMixin).

    Planned columns:
    - id: Mapped[int] primary key
    - patient_id: Mapped[int] foreign key -> m08_dashboard.Patient
    - rxcui: Mapped[str | None] RxNorm concept id
    - brand_name: Mapped[str | None] e.g. a Pakistani brand name
    - generic_name: Mapped[str]
    - dose: Mapped[str]
    - frequency: Mapped[str]
    - started_at: Mapped[datetime]
    - stopped_at: Mapped[datetime | None]
    - current_safety_rating: Mapped[str] "safe" | "caution" | "unsafe"
    """


class MedicationSafetyRating:
    """TODO: SQLAlchemy model (inherit app.db.base.Base + TimestampMixin).

    Planned columns (one row per recheck, forming the rating history):
    - id: Mapped[int] primary key
    - medication_id: Mapped[int] foreign key -> Medication
    - rating: Mapped[str] "safe" | "caution" | "unsafe"
    - reason: Mapped[str] why the rating changed (e.g. "eGFR dropped below 45")
    - egfr_at_rating: Mapped[float | None]
    - liver_function_at_rating: Mapped[str | None]
    - suggested_alternative_id: Mapped[int | None]
    - rated_at: Mapped[datetime]
    """
