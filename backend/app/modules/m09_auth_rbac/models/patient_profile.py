"""A patient's date of birth and gender, collected at registration.

Design choice: this lives in m09_auth_rbac (not on m08_dashboard.Patient)
because it is login/account data, not a clinical record - Module 7/8 will
link their own Patient row to this user by user_id once that table stops
being a stub. Keeping registration data separate from clinical data means
Module 8's Patient model can be redesigned later without touching auth.

Belongs to: Module 9 Login & Role-Based Access.
"""

import uuid
from datetime import date

from sqlalchemy import Date, ForeignKey
from sqlalchemy import Enum as SAEnum
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin
from app.modules.m09_auth_rbac.models.enums import Gender


class PatientProfile(Base, TimestampMixin):
    __tablename__ = "patient_profiles"

    user_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    date_of_birth: Mapped[date] = mapped_column(Date, nullable=False)
    gender: Mapped[Gender] = mapped_column(
        SAEnum(Gender, name="gender", native_enum=True), nullable=False
    )

    user: Mapped["User"] = relationship(back_populates="patient_profile")  # noqa: F821

    def __repr__(self) -> str:  # pragma: no cover - debugging aid only
        return f"<PatientProfile user_id={self.user_id}>"
