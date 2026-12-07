"""Short-lived one-time codes used for email verification and password reset.

Belongs to: Module 9 Login & Role-Based Access.
"""


class EmailCode:
    """TODO: SQLAlchemy model (inherit app.db.base.Base + TimestampMixin).

    Planned columns:
    - id: Mapped[int] primary key
    - user_id: Mapped[int] foreign key -> User
    - code: Mapped[str] short numeric/alnum code, shown to the user
    - purpose: Mapped[str] "verify_email" | "reset_password"
    - expires_at: Mapped[datetime] now() + settings.EMAIL_CODE_MINUTES
    - used_at: Mapped[datetime | None]
    """
