"""Patient dose reminders and the taken/missed log.

Belongs to: Module 7 Patient Portal.
"""


class Reminder:
    """TODO: SQLAlchemy model (inherit app.db.base.Base + TimestampMixin).

    Planned columns:
    - id: Mapped[int] primary key
    - patient_user_id: Mapped[int] foreign key -> m09_auth_rbac.User
    - medication_id: Mapped[int] foreign key -> m04_riskbridge.Medication
    - time_of_day: Mapped[time]
    - active: Mapped[bool] default True
    """


class ReminderLog:
    """TODO: SQLAlchemy model (inherit app.db.base.Base + TimestampMixin).

    Planned columns (see also m07_patient_portal.models.dose_log.DoseLog):
    - id: Mapped[int] primary key
    - reminder_id: Mapped[int] foreign key -> Reminder
    - due_at: Mapped[datetime]
    - status: Mapped[str] "taken" | "missed" | "snoozed"
    - responded_at: Mapped[datetime | None]
    """
