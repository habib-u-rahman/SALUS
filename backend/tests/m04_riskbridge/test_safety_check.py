"""recheck_patient_medicines: interaction, duplicate-ingredient, and
allergy warnings - open, reopen, and resolve.

Belongs to: Module 4 RiskBridge (minimum slice for Module 7 Patient Portal).
"""

from datetime import UTC, datetime

from app.modules.m01_data_intake.models.enums import AllergyStatus
from app.modules.m01_data_intake.models.patient_allergy import PatientAllergy
from app.modules.m04_riskbridge.models.medication import (
    MedicationSafety,
    MedicationStatus,
    MedicationWarning,
    WarningKind,
    WarningSeverity,
    WarningStatus,
)
from app.modules.m04_riskbridge.services.safety_check import recheck_patient_medicines
from tests.m07_patient_portal.conftest import add_medicine


def test_brufen_disprin_interaction_opens_major_warning(db_session, owner_patient, owner_user):
    brufen = add_medicine(db_session, owner_patient, owner_user, brand_name="Brufen", generic_name="ibuprofen")
    add_medicine(db_session, owner_patient, owner_user, brand_name="Disprin", generic_name="aspirin")

    warnings = recheck_patient_medicines(db_session, owner_patient.id)

    assert len(warnings) == 1
    warning = warnings[0]
    assert warning.kind == WarningKind.INTERACTION
    assert warning.severity == WarningSeverity.MAJOR
    # Warning ordering follows id string order (arbitrary, not insertion
    # order) - either direction is a correct match for the Figma wording.
    assert warning.title in (
        "Brufen and Disprin may not be safe together",
        "Disprin and Brufen may not be safe together",
    )
    db_session.refresh(brufen)
    assert brufen.current_safety == MedicationSafety.UNSAFE


def test_stopping_one_medicine_resolves_the_interaction_warning(db_session, owner_patient, owner_user):
    brufen = add_medicine(db_session, owner_patient, owner_user, brand_name="Brufen", generic_name="ibuprofen")
    disprin = add_medicine(db_session, owner_patient, owner_user, brand_name="Disprin", generic_name="aspirin")
    recheck_patient_medicines(db_session, owner_patient.id)

    brufen.status = MedicationStatus.STOPPED
    db_session.flush()
    recheck_patient_medicines(db_session, owner_patient.id)

    warning = db_session.query(MedicationWarning).filter_by(patient_id=owner_patient.id).one()
    assert warning.status == WarningStatus.RESOLVED
    db_session.refresh(disprin)
    assert disprin.current_safety == MedicationSafety.SAFE


def test_reopening_a_resolved_warning(db_session, owner_patient, owner_user):
    brufen = add_medicine(db_session, owner_patient, owner_user, brand_name="Brufen", generic_name="ibuprofen")
    add_medicine(db_session, owner_patient, owner_user, brand_name="Disprin", generic_name="aspirin")
    recheck_patient_medicines(db_session, owner_patient.id)

    brufen.status = MedicationStatus.STOPPED
    db_session.flush()
    recheck_patient_medicines(db_session, owner_patient.id)
    warning = db_session.query(MedicationWarning).filter_by(patient_id=owner_patient.id).one()
    assert warning.status == WarningStatus.RESOLVED

    brufen.status = MedicationStatus.ACTIVE
    db_session.flush()
    newly_open = recheck_patient_medicines(db_session, owner_patient.id)

    assert len(newly_open) == 1
    db_session.refresh(warning)
    assert warning.status == WarningStatus.OPEN
    assert warning.acknowledged_at is None


def test_duplicate_ingredient_warning(db_session, owner_patient, owner_user):
    add_medicine(db_session, owner_patient, owner_user, brand_name="Panadol", generic_name="paracetamol")
    add_medicine(db_session, owner_patient, owner_user, brand_name="Calpol", generic_name="paracetamol")

    warnings = recheck_patient_medicines(db_session, owner_patient.id)

    assert len(warnings) == 1
    assert warnings[0].kind == WarningKind.DUPLICATE_INGREDIENT
    assert "paracetamol" in warnings[0].title


def test_allergy_match_warning(db_session, owner_patient, owner_user):
    db_session.add(
        PatientAllergy(
            patient_id=owner_patient.id, substance="penicillin", status=AllergyStatus.ACTIVE,
            recorded_at=datetime.now(UTC),
        )
    )
    db_session.flush()
    add_medicine(db_session, owner_patient, owner_user, brand_name="Augmentin", generic_name="amoxicillin + penicillin")

    warnings = recheck_patient_medicines(db_session, owner_patient.id)

    assert len(warnings) == 1
    assert warnings[0].kind == WarningKind.ALLERGY
    assert warnings[0].severity == WarningSeverity.MAJOR


def test_no_warnings_for_unrelated_medicines(db_session, owner_patient, owner_user):
    add_medicine(db_session, owner_patient, owner_user, brand_name="Panadol", generic_name="paracetamol")
    add_medicine(db_session, owner_patient, owner_user, brand_name="Glucophage", generic_name="metformin")

    warnings = recheck_patient_medicines(db_session, owner_patient.id)

    assert warnings == []
