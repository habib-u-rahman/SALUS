"""Question-answering assistant conversation history, so answers and their
citations can be reviewed later.

Belongs to: Module 6 Plain-Language Reports & Assistant.
"""


class AssistantMessage:
    """TODO: SQLAlchemy model (inherit app.db.base.Base + TimestampMixin).

    Planned columns:
    - id: Mapped[int] primary key
    - user_id: Mapped[int] foreign key -> m09_auth_rbac.User
    - role: Mapped[str] "user" | "assistant"
    - content: Mapped[str]
    - citations: Mapped[dict] JSON, source records/labels the answer cites
    - asked_at: Mapped[datetime]
    """
