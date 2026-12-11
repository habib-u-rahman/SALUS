"""FHIR round-trip: Observation, the blood-pressure panel, and
AllergyIntolerance (fhir/converters.py).

Belongs to: Module 1 Data Intake.
"""

from datetime import UTC, datetime

import pytest

from app.core.errors import AppError
from app.modules.m01_data_intake.fhir.converters import (
    allergy_to_fhir,
    bp_panel_to_fhir,
    fhir_to_allergy,
    fhir_to_observation,
    observation_to_fhir,
    patient_to_fhir,
)

NOW = datetime(2026, 6, 1, 12, 0, 0, tzinfo=UTC)


def test_observation_round_trip():
    fhir_json = observation_to_fhir(patient_id="p1", key="heart_rate", value=118, effective_at=NOW)
    assert fhir_json["resourceType"] == "Observation"
    assert fhir_json["code"]["coding"][0]["code"] == "8867-4"

    parsed = fhir_to_observation(fhir_json)
    assert len(parsed) == 1
    assert parsed[0]["key"] == "heart_rate"
    assert parsed[0]["value"] == 118.0
    assert parsed[0]["unit"] == "/min"
    assert parsed[0]["effective_at"] == NOW


def test_observation_value_text_round_trip():
    fhir_json = observation_to_fhir(
        patient_id="p1", key="consciousness", value_text="confused", effective_at=NOW
    )
    parsed = fhir_to_observation(fhir_json)
    assert parsed[0]["key"] == "consciousness"
    assert parsed[0]["value_text"] == "confused"


def test_bp_panel_round_trip():
    fhir_json = bp_panel_to_fhir(patient_id="p1", systolic=92, diastolic=58, effective_at=NOW)
    assert fhir_json["code"]["coding"][0]["code"] == "85354-9"
    assert len(fhir_json["component"]) == 2

    parsed = fhir_to_observation(fhir_json)
    by_key = {p["key"]: p for p in parsed}
    assert by_key["systolic_bp"]["value"] == 92.0
    assert by_key["diastolic_bp"]["value"] == 58.0


def test_fhir_to_observation_rejects_malformed_resource():
    with pytest.raises(AppError) as exc_info:
        fhir_to_observation({"resourceType": "Observation"})  # missing required fields
    assert exc_info.value.code == "invalid_fhir"
    assert exc_info.value.status_code == 422


def test_fhir_to_observation_rejects_unrecognised_loinc_code():
    fhir_json = {
        "resourceType": "Observation", "status": "final",
        "code": {"coding": [{"system": "http://loinc.org", "code": "0000-0"}]},
        "subject": {"reference": "Patient/p1"},
        "effectiveDateTime": NOW.isoformat(),
        "valueQuantity": {"value": 1, "unit": "x"},
    }
    with pytest.raises(AppError) as exc_info:
        fhir_to_observation(fhir_json)
    assert exc_info.value.code == "unknown_measurement"


def test_allergy_round_trip():
    fhir_json = allergy_to_fhir(
        patient_id="p1", substance="penicillin", reaction="rash", severity="moderate",
        recorded_at=NOW,
    )
    assert fhir_json["resourceType"] == "AllergyIntolerance"

    parsed = fhir_to_allergy(fhir_json)
    assert parsed["substance"] == "penicillin"
    assert parsed["reaction"] == "rash"
    assert parsed["severity"] == "moderate"
    assert parsed["status"] == "active"


def test_fhir_to_allergy_rejects_malformed_resource():
    with pytest.raises(AppError) as exc_info:
        fhir_to_allergy({"resourceType": "AllergyIntolerance"})  # missing required `patient`
    assert exc_info.value.code == "invalid_fhir"


def test_patient_to_fhir():
    fhir_json = patient_to_fhir(
        patient_id="p1", full_name="Ali Raza", date_of_birth=NOW.date(), sex="male"
    )
    assert fhir_json["resourceType"] == "Patient"
    assert fhir_json["name"][0]["text"] == "Ali Raza"
    assert fhir_json["gender"] == "male"
