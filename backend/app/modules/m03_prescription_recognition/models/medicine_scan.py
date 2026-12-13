"""An uploaded medicine-box/strip or prescription photo and what the
recognizer (vision/) read from it - replaces the old Prescription stub
(renamed: a "medicine scan" also covers a plain box/strip photo, not
just a handwritten prescription). Module 3 (Alishba) builds the real
CNN/OCR recognizer; for now vision/demo_recognizer.py provides a
Tesseract + brand-table DemoRecognizer behind the same interface.

Belongs to: Module 3 Prescription & Medicine Recognition (minimum slice
for Module 7 Patient Portal).
"""

import uuid
from enum import StrEnum

from sqlalchemy import Enum as SAEnum
from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class ScanKind(StrEnum):
    BOX_OR_STRIP = "box_or_strip"
    PRESCRIPTION = "prescription"


class ScanStatus(StrEnum):
    UPLOADED = "uploaded"
    READ = "read"
    NEEDS_MANUAL_ENTRY = "needs_manual_entry"
    CONFIRMED = "confirmed"
    DISCARDED = "discarded"


class MedicineScan(Base, TimestampMixin):
    __tablename__ = "medicine_scans"

    patient_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("patients.id"), nullable=False
    )
    uploaded_by: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    kind: Mapped[ScanKind] = mapped_column(
        SAEnum(ScanKind, name="scan_kind", native_enum=True), nullable=False
    )
    image_path: Mapped[str] = mapped_column(String(300), nullable=False)
    status: Mapped[ScanStatus] = mapped_column(
        SAEnum(ScanStatus, name="scan_status", native_enum=True),
        nullable=False,
        default=ScanStatus.UPLOADED,
    )
    raw_text: Mapped[str | None] = mapped_column(Text)
    # List of candidate dicts: {brand, generic, strength, form, frequency, confidence}.
    extracted: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)

    patient: Mapped["Patient"] = relationship(foreign_keys=[patient_id])  # noqa: F821

    def __repr__(self) -> str:  # pragma: no cover - debugging aid only
        return f"<MedicineScan {self.kind.value} status={self.status.value}>"
