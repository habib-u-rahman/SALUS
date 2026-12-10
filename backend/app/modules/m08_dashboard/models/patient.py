"""Patients and beds.

Doctor/nurse-to-patient assignments live in their own file,
models/assignment.py. Ward now lives in models/ward.py (built early as a
real table, for Module 9 staff registration/approval) - this file stays
focused on the patient record and beds.

Belongs to: Module 8 Doctor & Nurse Dashboard.
"""


class Patient:
    """TODO: SQLAlchemy model (inherit app.db.base.Base + TimestampMixin).

    Planned columns:
    - id: Mapped[int] primary key
    - user_id: Mapped[int | None] foreign key -> m09_auth_rbac.User (if the
      patient also has a portal login)
    - full_name: Mapped[str]
    - date_of_birth: Mapped[date]
    - bed_id: Mapped[int | None] foreign key -> Bed
    - admitted_at: Mapped[datetime | None]
    - is_simulated: Mapped[bool] default True (demo generator patients)
    """


class Bed:
    """TODO: SQLAlchemy model (inherit app.db.base.Base + TimestampMixin).

    Planned columns:
    - id: Mapped[int] primary key
    - ward_id: Mapped[int] foreign key -> Ward
    - label: Mapped[str] e.g. "ICU-3"
    - is_occupied: Mapped[bool] default False
    """
