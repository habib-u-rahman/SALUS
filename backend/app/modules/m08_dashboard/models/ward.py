"""Hospital wards/departments: the list doctors "Department" and nurses
"Ward" dropdowns (Figma screens 03/04) are populated from, and what
staff_profiles.ward_id points at. Pulled out of models/patient.py and
built early (ahead of the rest of Module 8) because Module 9 registration
and admin approval both need a real wards table to assign staff to.

Belongs to: Module 8 Doctor & Nurse Dashboard (table only - beds and the
patient/bed relationship are still TODO in models/patient.py).
"""

from enum import StrEnum

from sqlalchemy import Boolean, String
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class WardKind(StrEnum):
    WARD = "ward"
    ICU = "icu"
    EMERGENCY = "emergency"
    DEPARTMENT = "department"


class Ward(Base, TimestampMixin):
    __tablename__ = "wards"

    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    code: Mapped[str | None] = mapped_column(String(20))
    kind: Mapped[WardKind] = mapped_column(
        SAEnum(WardKind, name="ward_kind", native_enum=True), nullable=False
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    def __repr__(self) -> str:  # pragma: no cover - debugging aid only
        return f"<Ward {self.name!r}>"
