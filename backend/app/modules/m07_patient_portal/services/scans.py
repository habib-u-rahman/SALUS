"""Medicine-photo upload (Figma 11, 12): validates the file is really a
JPG/PNG (by content, not just its extension/claimed content-type) and
within the size limit, saves it under a random filename so the original
is never trusted, then runs it through Module 3's recognizer. Uploading
never adds a medicine - Figma 12's "Check details" always needs a
POST /portal/medicines to actually create one.

Belongs to: Module 7 Patient Portal.
"""

import uuid
from dataclasses import asdict
from io import BytesIO
from pathlib import Path

from PIL import Image, UnidentifiedImageError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import AppError
from app.modules.m03_prescription_recognition.models.medicine_scan import MedicineScan, ScanStatus
from app.modules.m03_prescription_recognition.vision.recognizer import get_recognizer
from app.modules.m08_dashboard.models.patient import Patient
from app.modules.m09_auth_rbac.models.user import User

_ALLOWED_FORMATS = {"JPEG": "jpg", "PNG": "png"}


def _validate_and_detect_extension(content: bytes) -> str:
    if len(content) > settings.MEDICINE_SCAN_MAX_MB * 1024 * 1024:
        raise AppError(
            "file_too_large", f"Image must be {settings.MEDICINE_SCAN_MAX_MB} MB or smaller.", 422
        )
    try:
        with Image.open(BytesIO(content)) as image:
            image.verify()  # reads and checks the actual image data, not just headers/extension
            image_format = image.format
    except (UnidentifiedImageError, OSError):
        image_format = None

    extension = _ALLOWED_FORMATS.get(image_format or "")
    if extension is None:
        raise AppError("invalid_file_type", "Only JPG or PNG images are accepted.", 422)
    return extension


def upload_and_recognize(
    db: Session, *, patient: Patient, current_user: User, kind: str, content: bytes,
) -> MedicineScan:
    extension = _validate_and_detect_extension(content)

    scans_dir = Path(settings.UPLOADS_DIR) / "scans" / str(patient.id)
    scans_dir.mkdir(parents=True, exist_ok=True)
    image_path = scans_dir / f"{uuid.uuid4()}.{extension}"
    image_path.write_bytes(content)

    scan = MedicineScan(
        patient_id=patient.id, uploaded_by=current_user.id, kind=kind, image_path=str(image_path),
        status=ScanStatus.UPLOADED, extracted=[],
    )
    db.add(scan)
    db.flush()

    candidates = get_recognizer().recognize(str(image_path), kind)
    scan.extracted = [asdict(candidate) for candidate in candidates]
    scan.status = ScanStatus.READ if candidates else ScanStatus.NEEDS_MANUAL_ENTRY

    db.commit()
    db.refresh(scan)
    return scan


def get_scan_or_404(db: Session, scan_id: uuid.UUID, patient: Patient) -> MedicineScan:
    scan = db.get(MedicineScan, scan_id)
    if scan is None or scan.patient_id != patient.id:
        raise AppError("not_found", "Scan not found.", 404)
    return scan


def discard_scan(db: Session, scan: MedicineScan) -> MedicineScan:
    scan.status = ScanStatus.DISCARDED
    db.commit()
    db.refresh(scan)
    return scan


def mark_confirmed(db: Session, scan: MedicineScan) -> None:
    scan.status = ScanStatus.CONFIRMED
    db.flush()
