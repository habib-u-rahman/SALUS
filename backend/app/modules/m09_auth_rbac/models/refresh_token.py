"""Issued refresh tokens, so a stolen/expired one can be revoked server-side
instead of trusting the JWT signature alone for the long-lived token.

Belongs to: Module 9 Login & Role-Based Access.
"""


class RefreshToken:
    """TODO: SQLAlchemy model (inherit app.db.base.Base + TimestampMixin).

    Planned columns:
    - id: Mapped[int] primary key
    - user_id: Mapped[int] foreign key -> User
    - token_hash: Mapped[str] store a hash, never the raw token
    - expires_at: Mapped[datetime] now() + settings.REFRESH_TOKEN_DAYS
    - revoked_at: Mapped[datetime | None]
    """
