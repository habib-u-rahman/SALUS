"""Medicine-photo upload: type/size/magic-byte checks, the demo
recogniser with Tesseract missing -> needs_manual_entry, and confirming
a scan into a real medicine.

Belongs to: Module 7 Patient Portal (plus the minimum Module 3 slice).
"""

import uuid
from io import BytesIO

from PIL import Image

from app.core.config import settings
from app.modules.m03_prescription_recognition.models.medicine_scan import ScanStatus
from tests.m01_data_intake.conftest import headers


def _png_bytes() -> bytes:
    buffer = BytesIO()
    Image.new("RGB", (20, 20), color="white").save(buffer, format="PNG")
    return buffer.getvalue()


def test_upload_png_without_tesseract_needs_manual_entry(client, owner_user):
    response = client.post(
        "/api/v1/portal/medicine-scans",
        data={"kind": "box_or_strip"},
        files={"file": ("box.png", _png_bytes(), "image/png")},
        headers=headers(owner_user),
    )
    assert response.status_code == 201, response.json()
    body = response.json()
    assert body["status"] == ScanStatus.NEEDS_MANUAL_ENTRY.value
    assert body["candidates"] == []


def test_upload_rejects_non_image_content_regardless_of_claimed_type(client, owner_user):
    response = client.post(
        "/api/v1/portal/medicine-scans",
        data={"kind": "box_or_strip"},
        files={"file": ("box.png", b"not actually a png", "image/png")},
        headers=headers(owner_user),
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "invalid_file_type"


def test_upload_rejects_oversized_file(client, owner_user, monkeypatch):
    monkeypatch.setattr(settings, "MEDICINE_SCAN_MAX_MB", 0)
    response = client.post(
        "/api/v1/portal/medicine-scans",
        data={"kind": "box_or_strip"},
        files={"file": ("box.png", _png_bytes(), "image/png")},
        headers=headers(owner_user),
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "file_too_large"


def test_discard_scan(client, owner_user):
    upload = client.post(
        "/api/v1/portal/medicine-scans",
        data={"kind": "prescription"},
        files={"file": ("rx.png", _png_bytes(), "image/png")},
        headers=headers(owner_user),
    )
    scan_id = upload.json()["id"]
    response = client.post(f"/api/v1/portal/medicine-scans/{scan_id}/discard", headers=headers(owner_user))
    assert response.status_code == 200
    assert response.json()["status"] == ScanStatus.DISCARDED.value


def test_confirming_a_scan_creates_medicine_and_marks_confirmed(client, owner_user, db_session):
    from app.modules.m03_prescription_recognition.models.medicine_scan import MedicineScan

    upload = client.post(
        "/api/v1/portal/medicine-scans",
        data={"kind": "box_or_strip"},
        files={"file": ("box.png", _png_bytes(), "image/png")},
        headers=headers(owner_user),
    )
    scan_id = upload.json()["id"]

    response = client.post(
        "/api/v1/portal/medicines",
        json={
            "brand_name": "Panadol", "generic_name": "paracetamol", "strength": "500 mg", "form": "tablet",
            "dose_text": "1 tablet", "frequency": "once_daily", "timing": "any", "prescriber_type": "self",
            "scan_id": scan_id,
        },
        headers=headers(owner_user),
    )
    assert response.status_code == 201, response.json()
    assert response.json()["source"] == "photo_box"

    scan = db_session.get(MedicineScan, uuid.UUID(scan_id))
    assert scan.status == ScanStatus.CONFIRMED
