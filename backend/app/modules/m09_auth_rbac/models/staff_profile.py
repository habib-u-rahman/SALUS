"""Doctor (PMDC) / nurse (PNC) licence details and admin approval state for
staff accounts, which stay pending until an administrator approves them.

Belongs to: Module 9 Login & Role-Based Access.
"""


class StaffProfile:
    """TODO: SQLAlchemy model (inherit app.db.base.Base + TimestampMixin).

    Planned columns:
    - id: Mapped[int] primary key
    - user_id: Mapped[int] foreign key -> User, unique (one profile per staff user)
    - licence_number: Mapped[str] PMDC number (doctor) or PNC number (nurse)
    - licence_verified: Mapped[bool] default False
    - approved_by_user_id: Mapped[int | None] foreign key -> User (an admin)
    - approved_at: Mapped[datetime | None]
    - rejection_reason: Mapped[str | None]
    """
