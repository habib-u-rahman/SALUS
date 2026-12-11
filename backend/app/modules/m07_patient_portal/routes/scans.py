"""Add medicine by photo (Figma 11, 12).

Belongs to: Module 7 Patient Portal.
"""

import uuid

from fastapi import APIRouter, Depends, File, Form, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.db.session import get_db
from app.modules.m03_prescription_recognition.models.medicine_scan import MedicineScan
from app.modules.m07_patient_portal.schemas.scan import CandidateOut, ScanOut
from app.modules.m07_patient_portal.services import scans as scans_service
from app.modules.m07_patient_portal.services.access import resolve_portal_patient
from app.modules.m08_dashboard.models.patient import Patient
from app.modules.m09_auth_rbac.models.enums import UserRole
from app.modules.m09_auth_rbac.models.user import User
from app.modules.m09_auth_rbac.permissions import check_portal_access, require_role

router = APIRouter(prefix="/portal", tags=["portal-scans"])


def _to_out(scan) -> ScanOut:
    return ScanOut(
        id=scan.id, patient_id=scan.patient_id, kind=scan.kind.value, status=scan.status.value,
        raw_text=scan.raw_text, candidates=[CandidateOut(**c) for c in (scan.extracted or [])],
    )


@router.post("/medicine-scans", response_model=ScanOut, status_code=201)
@router.post("/patients/{patient_id}/medicine-scans", response_model=ScanOut, status_code=201)
async def upload_scan(
    kind: str = Form(...),
    file: UploadFile = File(...),
    patient_id: uuid.UUID | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.PATIENT)),
) -> ScanOut:
    patient = resolve_portal_patient(db, current_user, patient_id, write=True)
    content = await file.read()
    scan = scans_service.upload_and_recognize(
        db, patient=patient, current_user=current_user, kind=kind, content=content,
    )
    return _to_out(scan)


@router.get("/medicine-scans/{scan_id}", response_model=ScanOut)
def get_scan(
    scan_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.PATIENT)),
) -> ScanOut:
    scan = db.get(MedicineScan, scan_id)
    if scan is None:
        raise AppError("not_found", "Scan not found.", 404)
    patient = db.get(Patient, scan.patient_id)
    check_portal_access(db, current_user, patient)
    return _to_out(scan)


@router.get("/medicine-scans/{scan_id}/image")
def get_scan_image(
    scan_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.PATIENT)),
) -> FileResponse:
    """Streams the photo to its owner only - never a public URL."""
    scan = db.get(MedicineScan, scan_id)
    if scan is None:
        raise AppError("not_found", "Scan not found.", 404)
    patient = db.get(Patient, scan.patient_id)
    check_portal_access(db, current_user, patient)
    return FileResponse(scan.image_path)


@router.post("/medicine-scans/{scan_id}/discard", response_model=ScanOut)
def discard_scan(
    scan_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.PATIENT)),
) -> ScanOut:
    scan = db.get(MedicineScan, scan_id)
    if scan is None:
        raise AppError("not_found", "Scan not found.", 404)
    patient = db.get(Patient, scan.patient_id)
    check_portal_access(db, current_user, patient, write=True)
    scan = scans_service.discard_scan(db, scan)
    return _to_out(scan)
