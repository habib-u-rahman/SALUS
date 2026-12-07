"""Users table plus role (patient/doctor/nurse/admin) and account status (pending/approved/suspended).

Belongs to: Module 9 Login & Role-Based Access.
"""


class User:
    """TODO: SQLAlchemy model (inherit app.db.base.Base + TimestampMixin).

    Planned columns:
    - id: Mapped[int] primary key
    - email: Mapped[str] unique
    - hashed_password: Mapped[str]
    - full_name: Mapped[str]
    - role: Mapped[str] "patient" | "doctor" | "nurse" | "admin"
    - status: Mapped[str] "pending_verification" | "pending_approval" | "active" | "suspended"
    - is_email_verified: Mapped[bool] default False
    - created_at / updated_at: from TimestampMixin

    Doctor/nurse-specific licence fields live on StaffProfile
    (see m09_auth_rbac/models/staff_profile.py), not here.
    """
