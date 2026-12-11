"""Combined medicine list (Figma 09, 10, 12).

Belongs to: Module 7 Patient Portal.
"""

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.db.session import get_db
from app.modules.m04_riskbridge.models.medication import (
    Medication,
    MedicationForm,
    MedicationFrequency,
    MedicationTiming,
)
from app.modules.m04_riskbridge.services import pk_brands
from app.modules.m07_patient_portal.schemas.medicine import (
    BrandSearchResult,
    MedicineCreate,
    MedicineListRow,
    MedicineOut,
    MedicineUpdate,
    PortalOptionsOut,
    PrescriberOut,
    StopMedicineRequest,
)
from app.modules.m07_patient_portal.services import medicines as medicines_service
from app.modules.m07_patient_portal.services.access import resolve_portal_patient
from app.modules.m08_dashboard.models.patient import Patient
from app.modules.m09_auth_rbac.models.enums import UserRole
from app.modules.m09_auth_rbac.models.user import User
from app.modules.m09_auth_rbac.permissions import check_portal_access, require_role

router = APIRouter(prefix="/portal", tags=["portal-medicines"])


def _row_out(db: Session, medication: Medication) -> MedicineListRow:
    return MedicineListRow(
        id=medication.id, brand_name=medication.brand_name,
        display_name=medicines_service.display_name(medication), dose_text=medication.dose_text,
        how_often=medicines_service.how_often_text(medication),
        prescribed_by=medicines_service.prescribed_by_text(medication, db),
        safety=medication.current_safety.value, status=medication.status.value,
    )


def _full_out(db: Session, medication: Medication) -> MedicineOut:
    return MedicineOut(
        id=medication.id, patient_id=medication.patient_id, brand_name=medication.brand_name,
        generic_name=medication.generic_name, rxcui=medication.rxcui, strength=medication.strength,
        form=medication.form.value, dose_text=medication.dose_text, frequency=medication.frequency.value,
        frequency_note=medication.frequency_note, timing=medication.timing.value,
        prescriber_type=medication.prescriber_type.value, prescriber_user_id=medication.prescriber_user_id,
        prescriber_name=medication.prescriber_name, prescriber_clinic=medication.prescriber_clinic,
        start_date=medication.start_date, end_date=medication.end_date, status=medication.status.value,
        stopped_reason=medication.stopped_reason, source=medication.source.value, notes=medication.notes,
        current_safety=medication.current_safety.value, can_edit=medicines_service.can_edit(medication),
    )


@router.get("/medicines", response_model=list[MedicineListRow])
@router.get("/patients/{patient_id}/medicines", response_model=list[MedicineListRow])
def list_medicines(
    patient_id: uuid.UUID | None = None,
    q: str | None = None,
    status: str | None = "active",
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.PATIENT)),
) -> list[MedicineListRow]:
    patient = resolve_portal_patient(db, current_user, patient_id)
    rows = medicines_service.list_medicines(db, patient, q=q, status=status)
    return [_row_out(db, m) for m in rows]


def _get_medicine_or_404(db: Session, medicine_id: uuid.UUID) -> Medication:
    medication = db.get(Medication, medicine_id)
    if medication is None:
        raise AppError("not_found", "Medicine not found.", 404)
    return medication


@router.get("/medicines/{medicine_id}", response_model=MedicineOut)
def get_medicine(
    medicine_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.PATIENT)),
) -> MedicineOut:
    medication = _get_medicine_or_404(db, medicine_id)
    patient = db.get(Patient, medication.patient_id)
    check_portal_access(db, current_user, patient)
    return _full_out(db, medication)


@router.post("/medicines", response_model=MedicineOut, status_code=201)
@router.post("/patients/{patient_id}/medicines", response_model=MedicineOut, status_code=201)
def add_medicine(
    payload: MedicineCreate,
    patient_id: uuid.UUID | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.PATIENT)),
) -> MedicineOut:
    patient = resolve_portal_patient(db, current_user, patient_id, write=True)

    source = "manual"
    if payload.scan_id is not None:
        from app.modules.m03_prescription_recognition.models.medicine_scan import ScanKind
        from app.modules.m07_patient_portal.services.scans import get_scan_or_404, mark_confirmed

        scan = get_scan_or_404(db, payload.scan_id, patient)
        source = "photo_box" if scan.kind == ScanKind.BOX_OR_STRIP else "photo_prescription"
        mark_confirmed(db, scan)

    medication = medicines_service.create_medicine(
        db, patient=patient, current_user=current_user, brand_name=payload.brand_name,
        generic_name=payload.generic_name, rxcui=payload.rxcui, strength=payload.strength,
        form=payload.form, dose_text=payload.dose_text, frequency=payload.frequency,
        frequency_note=payload.frequency_note, timing=payload.timing,
        prescriber_type=payload.prescriber_type, prescriber_user_id=payload.prescriber_user_id,
        prescriber_name=payload.prescriber_name, prescriber_clinic=payload.prescriber_clinic,
        start_date=payload.start_date, notes=payload.notes, scan_id=payload.scan_id, source=source,
    )
    return _full_out(db, medication)


@router.patch("/medicines/{medicine_id}", response_model=MedicineOut)
def update_medicine(
    medicine_id: uuid.UUID,
    payload: MedicineUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.PATIENT)),
) -> MedicineOut:
    medication = _get_medicine_or_404(db, medicine_id)
    patient = db.get(Patient, medication.patient_id)
    check_portal_access(db, current_user, patient, write=True)

    medication = medicines_service.update_medicine(
        db, medication=medication, current_user=current_user, dose_text=payload.dose_text,
        frequency=payload.frequency, frequency_note=payload.frequency_note, timing=payload.timing,
        notes=payload.notes,
    )
    return _full_out(db, medication)


@router.post("/medicines/{medicine_id}/stop", response_model=MedicineOut)
def stop_medicine(
    medicine_id: uuid.UUID,
    payload: StopMedicineRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.PATIENT)),
) -> MedicineOut:
    medication = _get_medicine_or_404(db, medicine_id)
    patient = db.get(Patient, medication.patient_id)
    check_portal_access(db, current_user, patient, write=True)

    medication = medicines_service.stop_medicine(
        db, medication=medication, current_user=current_user, reason=payload.reason,
    )
    return _full_out(db, medication)


@router.get("/prescribers", response_model=list[PrescriberOut])
@router.get("/patients/{patient_id}/prescribers", response_model=list[PrescriberOut])
def list_prescribers(
    patient_id: uuid.UUID | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.PATIENT)),
) -> list[PrescriberOut]:
    patient = resolve_portal_patient(db, current_user, patient_id)
    rows = (
        db.query(Medication.prescriber_user_id)
        .filter(Medication.patient_id == patient.id, Medication.prescriber_user_id.isnot(None))
        .distinct()
        .all()
    )
    prescribers = []
    for (user_id,) in rows:
        doctor = db.get(User, user_id)
        if doctor is None:
            continue
        clinic = None
        if doctor.staff_profile:
            ward = doctor.staff_profile.ward
            clinic = ward.name if ward else None
        prescribers.append(PrescriberOut(user_id=doctor.id, full_name=doctor.full_name, clinic=clinic))
    return prescribers


@router.get("/medicine-search", response_model=list[BrandSearchResult])
def search_medicines(q: str, _current_user: User = Depends(require_role(UserRole.PATIENT))) -> list[BrandSearchResult]:
    return [
        BrandSearchResult(brand_name=e.brand_name, generic_name=e.generic_name, strength=e.strength, form=e.form)
        for e in pk_brands.search(q)
    ]


@router.get("/options", response_model=PortalOptionsOut)
def get_options(_current_user: User = Depends(require_role(UserRole.PATIENT))) -> PortalOptionsOut:
    from app.modules.m07_patient_portal.models.family_link import FamilyRelationship

    return PortalOptionsOut(
        forms=[f.value for f in MedicationForm],
        frequencies=[f.value for f in MedicationFrequency],
        timings=[t.value for t in MedicationTiming],
        relationships=[r.value for r in FamilyRelationship],
    )
