"""Uploaded prescription/medicine images and the text extracted from them.

Belongs to: Module 3 Prescription & Medicine Recognition.
"""


class Prescription:
    """TODO: SQLAlchemy model (inherit app.db.base.Base + TimestampMixin).

    Planned columns:
    - id: Mapped[int] primary key
    - patient_id: Mapped[int] foreign key -> m08_dashboard.Patient
    - image_path: Mapped[str] path under UPLOADS_DIR
    - kind: Mapped[str] "handwritten_prescription" | "medicine_photo"
    - ocr_text: Mapped[str | None] raw OCR output
    - extracted_medicine_name: Mapped[str | None]
    - extracted_dose: Mapped[str | None]
    - extracted_frequency: Mapped[str | None]
    - confidence: Mapped[float | None]
    - confirmed_by_user: Mapped[bool] default False
    """
