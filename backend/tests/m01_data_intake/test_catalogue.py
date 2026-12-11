"""Catalogue lookups and unit conversion (fhir/loinc_codes.py).

Belongs to: Module 1 Data Intake.
"""

import pytest

from app.modules.m01_data_intake.fhir import loinc_codes


def test_every_catalogue_entry_has_a_loinc_code_and_unit():
    for key, measurement in loinc_codes.CATALOGUE.items():
        assert measurement.key == key
        assert measurement.loinc
        assert measurement.category is not None


def test_by_code_round_trips():
    measurement = loinc_codes.get("heart_rate")
    assert loinc_codes.by_code(measurement.loinc) is measurement


def test_by_physionet_column():
    assert loinc_codes.by_physionet_column("HR").key == "heart_rate"
    assert loinc_codes.by_physionet_column("Resp").key == "respiratory_rate"
    assert loinc_codes.by_physionet_column("nonexistent") is None


def test_consciousness_loinc_code_was_corrected():
    """80288-4 'Level of consciousness' replaces the scaffold's incorrect
    placeholder 67775-7 - see fhir/loinc_codes.py's module docstring."""
    assert loinc_codes.get("consciousness").loinc == "80288-4"


@pytest.mark.parametrize(
    "key,value,unit,expected_value,expected_unit",
    [
        ("temperature", 98.6, "[degF]", 37.0, "Cel"),
        ("temperature", 100.4, "F", 38.0, "Cel"),
        ("creatinine", 88.4, "umol/L", 1.0, "mg/dL"),
        ("lactate", 18.0, "mg/dL", 2.0, "mmol/L"),
        ("glucose", 5.0, "mmol/L", 90.0, "mg/dL"),
        ("heart_rate", 80, "/min", 80, "/min"),
    ],
)
def test_convert_to_canonical(key, value, unit, expected_value, expected_unit):
    value_out, unit_out = loinc_codes.convert_to_canonical(key, value, unit)
    assert value_out == pytest.approx(expected_value, abs=0.01)
    assert unit_out == expected_unit


def test_convert_to_canonical_rejects_unknown_unit():
    with pytest.raises(ValueError, match="cannot convert"):
        loinc_codes.convert_to_canonical("heart_rate", 80, "km/h")


def test_convert_to_canonical_rejects_unknown_key():
    with pytest.raises(ValueError, match="unknown measurement"):
        loinc_codes.convert_to_canonical("not_a_real_key", 1, "x")
