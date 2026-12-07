"""Links between a patient account and family member accounts.

Belongs to: Module 7 Patient Portal.
"""


class FamilyLink:
    """TODO: SQLAlchemy model (inherit app.db.base.Base + TimestampMixin).

    Planned columns:
    - id: Mapped[int] primary key
    - patient_user_id: Mapped[int] foreign key -> m09_auth_rbac.User
    - family_member_user_id: Mapped[int] foreign key -> m09_auth_rbac.User
    - relationship: Mapped[str] e.g. "parent", "child", "spouse"
    - can_manage_medicines: Mapped[bool] default False
    """
