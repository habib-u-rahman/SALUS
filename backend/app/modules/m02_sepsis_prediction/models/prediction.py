"""Sepsis risk scores with confidence, produced by the LSTM model.

Belongs to: Module 2 Sepsis Prediction.
"""


class Prediction:
    """TODO: SQLAlchemy model (inherit app.db.base.Base + TimestampMixin).

    Planned columns:
    - id: Mapped[int] primary key
    - patient_id: Mapped[int] foreign key -> m08_dashboard.Patient
    - risk_score: Mapped[float] 0..1
    - confidence: Mapped[float] 0..1
    - model_name: Mapped[str] "lstm" | "gradient_boosting" | "qsofa"
    - scored_at: Mapped[datetime]
    - window_start: Mapped[datetime] start of the observation window used
    """
