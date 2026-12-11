"""Rejects incoming readings that are missing fields, impossible, stale,
duplicated, or belong to a discharged patient - so no model (NEWS2, the
Module 2 LSTM) ever runs on broken input. A value that is merely abnormal
(not impossible) is never rejected here - it is accepted and flagged; see
classify_reading.

Pure functions only: nothing here touches the database. The DB-aware
checks (duplicate detection, admission date, discharged status) take
their inputs already loaded by the caller (services/readings.py) and are
still plain functions, just with a slightly wider signature - no session
is threaded through this module, so every rule is independently
unit-testable with plain values.

Belongs to: Module 1 Data Intake.
"""

from datetime import datetime, timedelta

from app.core.errors import AppError
from app.modules.m01_data_intake.fhir import loinc_codes
from app.modules.m01_data_intake.fhir.loinc_codes import Measurement

FUTURE_TOLERANCE = timedelta(minutes=5)


def require_known_key(key: str) -> Measurement:
    measurement = loinc_codes.get(key)
    if measurement is None:
        raise AppError(
            "unknown_measurement", f"'{key}' is not a measurement SALUS recognises.", 422,
            fields={key: "Unknown measurement."},
        )
    return measurement


def require_present(key: str, value, *, field_name: str | None = None) -> None:
    if value is None:
        raise AppError(
            "missing_value", f"{field_name or key} is required.", 422,
            fields={field_name or key: "This field is required."},
        )


def convert_and_check_impossible(key: str, value: float, unit: str) -> tuple[float, str]:
    """Converts to the canonical unit (raising on an unrecognised unit) and
    rejects a physiologically impossible value. Returns (value, unit) in
    canonical form for the caller to store."""
    measurement = require_known_key(key)
    try:
        canonical_value, canonical_unit = loinc_codes.convert_to_canonical(key, value, unit)
    except ValueError as exc:
        raise AppError(
            "invalid_unit", str(exc), 422, fields={key: "Unrecognised unit for this measurement."}
        ) from exc

    if measurement.impossible_min is not None and canonical_value < measurement.impossible_min:
        raise AppError(
            "impossible_value",
            f"{measurement.display} is implausibly low.",
            422,
            fields={key: f"Must be at least {measurement.impossible_min} {measurement.unit}."},
        )
    if measurement.impossible_max is not None and canonical_value > measurement.impossible_max:
        raise AppError(
            "impossible_value",
            f"{measurement.display} is implausibly high.",
            422,
            fields={key: f"Must be at most {measurement.impossible_max} {measurement.unit}."},
        )
    return canonical_value, canonical_unit


def check_bp_pair(systolic: float, diastolic: float) -> None:
    """Cross-field rule: a diastolic reading can never exceed its systolic."""
    if diastolic >= systolic:
        raise AppError(
            "impossible_value",
            "Diastolic blood pressure cannot be the same as or higher than systolic.",
            422,
            fields={"diastolic_bp": "Must be lower than systolic blood pressure."},
        )


def classify_reading(key: str, value: float) -> tuple[list[str], str]:
    """Figma-style label for an ACCEPTED value, e.g. ("high", "High ·
    normal is 60 to 100"). Returns (flags, label); flags is empty and the
    label says "Normal" when the value is inside the normal range."""
    measurement = require_known_key(key)
    if measurement.normal_min is None and measurement.normal_max is None:
        return [], "Recorded"

    low = measurement.normal_min
    high = measurement.normal_max
    default_text = (
        f"normal is {low} to {high}" if low is not None and high is not None else ""
    )

    if low is not None and value < low:
        severe = measurement.impossible_min is not None and (
            value <= measurement.impossible_min + (low - measurement.impossible_min) * 0.25
        )
        text = measurement.low_text or measurement.normal_text or default_text
        label = f"{measurement.low_word} · {text}" if text else measurement.low_word
        return ["critical" if severe else "low"], label
    if high is not None and value > high:
        severe = measurement.impossible_max is not None and (
            value >= high + (measurement.impossible_max - high) * 0.75
        )
        text = measurement.normal_text or default_text
        label = f"{measurement.high_word} · {text}" if text else measurement.high_word
        return ["critical" if severe else "high"], label
    return [], "Normal"


def classify_consciousness(level: str) -> tuple[list[str], str]:
    if level == "alert":
        return [], "Alert"
    return ["critical"], "New confusion is a warning sign" if level == "confused" else "Warning sign"


def check_not_future(effective_at: datetime, *, now: datetime) -> None:
    if effective_at > now + FUTURE_TOLERANCE:
        raise AppError(
            "effective_at_in_future",
            "The measurement time cannot be more than 5 minutes in the future.",
            422,
            fields={"measured_at": "Cannot be in the future."},
        )


def check_not_before_admission(effective_at: datetime, *, admitted_at: datetime) -> None:
    """Manual entry only - the generator/FHIR API may legitimately backfill
    earlier simulated history before "now", so callers only apply this to
    nurse/doctor-entered readings."""
    if effective_at < admitted_at:
        raise AppError(
            "effective_at_before_admission",
            "The measurement time is before this patient's admission.",
            422,
            fields={"measured_at": "Cannot be before the patient was admitted."},
        )


def check_not_discharged(patient_status: str) -> None:
    if patient_status == "discharged":
        raise AppError(
            "patient_discharged", "This patient has been discharged.", 409
        )


def raise_duplicate() -> None:
    raise AppError(
        "duplicate_reading", "This exact reading has already been recorded.", 409
    )
