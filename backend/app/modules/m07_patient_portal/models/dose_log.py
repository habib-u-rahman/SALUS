"""Record of each dose a patient actually took or missed, shown on the
patient's medicine history. Distinct from Reminder/ReminderLog
(models/reminder.py), which track when a dose was *due*: a DoseLog entry
can also be created from a dose the patient logs manually, with no
reminder behind it.

Belongs to: Module 7 Patient Portal.
"""


class DoseLog:
    """TODO: SQLAlchemy model (inherit app.db.base.Base + TimestampMixin).

    Planned columns:
    - id: Mapped[int] primary key
    - patient_user_id: Mapped[int] foreign key -> m09_auth_rbac.User
    - medication_id: Mapped[int] foreign key -> m04_riskbridge.Medication
    - taken_at: Mapped[datetime | None] null if missed
    - status: Mapped[str] "taken" | "missed"
    - logged_via: Mapped[str] "reminder" | "manual"
    """
