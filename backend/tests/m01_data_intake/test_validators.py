"""Every validation rule in fhir/validators.py.

Belongs to: Module 1 Data Intake.
"""

from datetime import UTC, datetime, timedelta

import pytest

from app.core.errors import AppError
from app.modules.m01_data_intake.fhir import loinc_codes, validators


def test_convert_and_check_impossible_accepts_in_range():
    value, unit = validators.convert_and_check_impossible("heart_rate", 80, "/min")
    assert value == 80
    assert unit == "/min"


@pytest.mark.parametrize(
    "key,value",
    [
        ("heart_rate", 19), ("heart_rate", 301),
        ("respiratory_rate", 1), ("respiratory_rate", 81),
        ("systolic_bp", 39), ("systolic_bp", 301),
        ("diastolic_bp", 14), ("diastolic_bp", 201),
        ("temperature", 24), ("temperature", 46),
        ("spo2", 39), ("spo2", 101),
        ("lactate", -1), ("lactate", 31),
        ("creatinine", 0.05), ("creatinine", 26),
        ("wbc", -1), ("wbc", 301),
        ("platelets", 0), ("platelets", 2001),
    ],
)
def test_impossible_values_are_rejected(key, value):
    unit = loinc_codes.get(key).unit
    with pytest.raises(AppError) as exc_info:
        validators.convert_and_check_impossible(key, value, unit)
    assert exc_info.value.code == "impossible_value"
    assert exc_info.value.status_code == 422


def test_unknown_measurement_is_rejected():
    with pytest.raises(AppError) as exc_info:
        validators.require_known_key("not_a_real_measurement")
    assert exc_info.value.code == "unknown_measurement"


def test_unrecognised_unit_is_rejected():
    with pytest.raises(AppError) as exc_info:
        validators.convert_and_check_impossible("heart_rate", 80, "km/h")
    assert exc_info.value.code == "invalid_unit"


def test_require_present_rejects_missing_value():
    with pytest.raises(AppError) as exc_info:
        validators.require_present("heart_rate", None)
    assert exc_info.value.code == "missing_value"


def test_bp_pair_rejects_diastolic_gte_systolic():
    with pytest.raises(AppError) as exc_info:
        validators.check_bp_pair(systolic=90, diastolic=90)
    assert exc_info.value.code == "impossible_value"
    validators.check_bp_pair(systolic=120, diastolic=80)  # does not raise


def test_classify_reading_normal():
    flags, label = validators.classify_reading("heart_rate", 80)
    assert flags == []
    assert label == "Normal"


def test_classify_reading_high():
    flags, label = validators.classify_reading("heart_rate", 118)
    assert flags == ["high"]
    assert label == "High · normal is 60 to 100"


def test_classify_reading_low_systolic_uses_figma_wording():
    flags, label = validators.classify_reading("systolic_bp", 92)
    assert flags == ["low"]
    assert label == "Low · top number under 100"


def test_classify_reading_temperature_uses_fever_word():
    flags, label = validators.classify_reading("temperature", 38.9)
    assert flags == ["high"]
    assert label == "Fever · normal is 36.1 to 37.5"


def test_classify_consciousness():
    flags, label = validators.classify_consciousness("alert")
    assert flags == []
    assert label == "Alert"
    flags, label = validators.classify_consciousness("confused")
    assert flags == ["critical"]
    assert label == "New confusion is a warning sign"


def test_check_not_future_accepts_within_tolerance():
    now = datetime.now(UTC)
    validators.check_not_future(now + timedelta(minutes=4), now=now)


def test_check_not_future_rejects_beyond_tolerance():
    now = datetime.now(UTC)
    with pytest.raises(AppError) as exc_info:
        validators.check_not_future(now + timedelta(minutes=6), now=now)
    assert exc_info.value.code == "effective_at_in_future"


def test_check_not_before_admission():
    admitted_at = datetime.now(UTC)
    with pytest.raises(AppError) as exc_info:
        validators.check_not_before_admission(admitted_at - timedelta(hours=1), admitted_at=admitted_at)
    assert exc_info.value.code == "effective_at_before_admission"
    validators.check_not_before_admission(admitted_at + timedelta(minutes=1), admitted_at=admitted_at)


def test_check_not_discharged():
    with pytest.raises(AppError) as exc_info:
        validators.check_not_discharged("discharged")
    assert exc_info.value.code == "patient_discharged"
    validators.check_not_discharged("admitted")


def test_raise_duplicate():
    with pytest.raises(AppError) as exc_info:
        validators.raise_duplicate()
    assert exc_info.value.code == "duplicate_reading"
    assert exc_info.value.status_code == 409
