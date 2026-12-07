"""Which nurse/doctor is assigned to which patient. Moved out of models.py
(the patient record) into its own file because an assignment links two
other tables (User and Patient) and changes independently of either one,
e.g. when a shift handover reassigns a nurse without touching the patient.

Belongs to: Module 8 Doctor & Nurse Dashboard.
"""


class Assignment:
    """TODO: SQLAlchemy model (inherit app.db.base.Base + TimestampMixin).

    Planned columns:
    - id: Mapped[int] primary key
    - patient_id: Mapped[int] foreign key -> Patient
    - user_id: Mapped[int] foreign key -> m09_auth_rbac.User (doctor or nurse)
    - role_in_case: Mapped[str] "doctor" | "nurse"
    - assigned_at: Mapped[datetime]
    - unassigned_at: Mapped[datetime | None]
    """
