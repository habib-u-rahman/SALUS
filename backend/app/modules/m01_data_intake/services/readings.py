"""Orchestrates one nurse "Save" (Figma 20): validates every value against
the catalogue (fhir/validators.py), classifies each as normal/flagged,
scores NEWS2 when all seven parameters are present, and - only for an
actual save, not a /check - converts to FHIR and persists one Observation
per value, all sharing one panel_id.

Belongs to: Module 1 Data Intake.
"""

import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.modules.m01_data_intake.fhir import converters, loinc_codes, validators
from app.modules.m01_data_intake.models.enums import (
    Consciousness,
    ObservationCategory,
    ObservationSource,
)
from app.modules.m01_data_intake.models.observation import Observation
from app.modules.m01_data_intake.schemas.observation import (
    FieldResult,
    LabResultIn,
    News2Breakdown,
    ReadingsCheckResponse,
    ReadingsRequest,
)
from app.modules.m01_data_intake.services.news2 import compute_news2

NEWS2_SLOTS = ("heart_rate", "systolic_bp", "temperature", "respiratory_rate", "spo2", "consciousness")


@dataclass
class _Checked:
    field_results: list[FieldResult] = field(default_factory=list)
    slot_flagged: dict[str, bool] = field(default_factory=dict)
    canonical: dict[str, float] = field(default_factory=dict)
    news2_inputs: dict[str, object] = field(default_factory=dict)


def _temperature_unit_code(temperature_unit: str) -> str:
    return "[degF]" if temperature_unit.strip().upper() == "F" else "Cel"


def _check_one(checked: _Checked, slot: str, key: str, value: float, unit: str) -> float:
    canonical_value, canonical_unit = validators.convert_and_check_impossible(key, value, unit)
    flags, label = validators.classify_reading(key, canonical_value)
    checked.field_results.append(
        FieldResult(key=key, value=canonical_value, unit=canonical_unit, flags=flags, label=label)
    )
    checked.slot_flagged[slot] = checked.slot_flagged.get(slot, False) or bool(flags)
    checked.canonical[key] = canonical_value
    return canonical_value


def check_fields(payload: ReadingsRequest) -> _Checked:
    """Pure validation + classification - no database access, so a 422
    (impossible value) never touches the DB. Raises AppError on the first
    invalid field (missing unit/impossible value/etc. - see
    fhir/validators.py); a /check call surfaces that 422 directly, a save
    never gets as far as writing anything."""
    checked = _Checked()

    if payload.heart_rate is not None:
        v = _check_one(checked, "heart_rate", "heart_rate", payload.heart_rate, "/min")
        checked.news2_inputs["heart_rate"] = v

    if payload.systolic_bp is not None and payload.diastolic_bp is not None:
        sv = _check_one(checked, "blood_pressure", "systolic_bp", payload.systolic_bp, "mm[Hg]")
        dv = _check_one(checked, "blood_pressure", "diastolic_bp", payload.diastolic_bp, "mm[Hg]")
        validators.check_bp_pair(sv, dv)
        checked.news2_inputs["systolic_bp"] = sv

    if payload.temperature is not None:
        unit = _temperature_unit_code(payload.temperature_unit)
        v = _check_one(checked, "temperature", "temperature", payload.temperature, unit)
        checked.news2_inputs["temperature"] = v

    if payload.respiratory_rate is not None:
        v = _check_one(checked, "respiratory_rate", "respiratory_rate", payload.respiratory_rate, "/min")
        checked.news2_inputs["respiratory_rate"] = v

    if payload.spo2 is not None:
        v = _check_one(checked, "spo2", "spo2", payload.spo2, "%")
        checked.news2_inputs["spo2"] = v

    if payload.consciousness is not None:
        level = Consciousness(payload.consciousness)  # raises ValueError on an unknown value
        flags, label = validators.classify_consciousness(level.value)
        checked.field_results.append(
            FieldResult(key="consciousness", value=0.0, unit="", flags=flags, label=label)
        )
        checked.slot_flagged["consciousness"] = bool(flags)
        checked.news2_inputs["consciousness"] = level.value

    return checked


def _news2_breakdown(checked: _Checked, *, supplemental_oxygen: bool) -> News2Breakdown | None:
    if not all(slot in checked.news2_inputs for slot in NEWS2_SLOTS):
        return None
    result = compute_news2(
        respiratory_rate=checked.news2_inputs["respiratory_rate"],
        spo2=checked.news2_inputs["spo2"],
        supplemental_oxygen=supplemental_oxygen,
        systolic_bp=checked.news2_inputs["systolic_bp"],
        heart_rate=checked.news2_inputs["heart_rate"],
        consciousness=checked.news2_inputs["consciousness"],
        temperature=checked.news2_inputs["temperature"],
    )
    return News2Breakdown(
        total=result.total, parts=result.parts, red_flags=result.red_flags, risk_band=result.risk_band
    )


def check_readings(payload: ReadingsRequest) -> ReadingsCheckResponse:
    checked = check_fields(payload)
    out_of_range_count = sum(1 for flagged in checked.slot_flagged.values() if flagged)
    out_of_range_total = len(checked.slot_flagged)
    return ReadingsCheckResponse(
        fields=checked.field_results,
        out_of_range_count=out_of_range_count,
        out_of_range_total=out_of_range_total,
        summary=f"{out_of_range_count} of {out_of_range_total} readings outside the safe range",
        news2=_news2_breakdown(checked, supplemental_oxygen=payload.supplemental_oxygen),
    )


def save_readings(
    db: Session,
    *,
    patient,
    payload: ReadingsRequest,
    source: ObservationSource,
    entered_by_user_id: uuid.UUID | None,
    generator_run_id: uuid.UUID | None = None,
    performer_id: str | None = None,
) -> tuple[list[Observation], News2Breakdown | None]:
    """Validates, then persists one Observation per value (all sharing one
    panel_id) in a single flush. Caller commits and publishes the
    "observations.recorded" event - this function only ever flushes, so a
    caller that decides to abort after calling this can still roll back."""
    validators.check_not_discharged(patient.status.value)

    now = datetime.now(UTC)
    effective_at = payload.measured_at or now
    validators.check_not_future(effective_at, now=now)
    if source == ObservationSource.MANUAL:
        validators.check_not_before_admission(effective_at, admitted_at=patient.admitted_at)

    checked = check_fields(payload)

    codes = [loinc_codes.get(key).loinc for key in checked.canonical]
    existing_codes = {
        row.code
        for row in db.query(Observation.code).filter(
            Observation.patient_id == patient.id,
            Observation.effective_at == effective_at,
            Observation.source == source,
            Observation.code.in_(codes),
        )
    } if codes else set()
    if existing_codes:
        validators.raise_duplicate()

    panel_id = uuid.uuid4()
    flags_by_key = {result.key: result.flags for result in checked.field_results}
    rows: list[Observation] = []

    bp_fhir = None
    if "systolic_bp" in checked.canonical and "diastolic_bp" in checked.canonical:
        bp_fhir = converters.bp_panel_to_fhir(
            patient_id=str(patient.id), systolic=checked.canonical["systolic_bp"],
            diastolic=checked.canonical["diastolic_bp"], effective_at=effective_at,
            performer_id=performer_id,
        )

    for key, value in checked.canonical.items():
        measurement = loinc_codes.get(key)
        fhir_json = bp_fhir if key in ("systolic_bp", "diastolic_bp") else converters.observation_to_fhir(
            patient_id=str(patient.id), key=key, value=value, effective_at=effective_at,
            performer_id=performer_id,
        )
        rows.append(
            Observation(
                patient_id=patient.id,
                category=measurement.category,
                code=measurement.loinc,
                name=key,
                value_num=value,
                unit=measurement.unit,
                effective_at=effective_at,
                received_at=now,
                source=source,
                entered_by_user_id=entered_by_user_id,
                generator_run_id=generator_run_id,
                flags=flags_by_key.get(key, []),
                panel_id=panel_id,
                fhir_json=fhir_json,
            )
        )

    if "consciousness" in checked.news2_inputs:
        fhir_json = converters.observation_to_fhir(
            patient_id=str(patient.id), key="consciousness",
            value_text=checked.news2_inputs["consciousness"], effective_at=effective_at,
            performer_id=performer_id,
        )
        rows.append(
            Observation(
                patient_id=patient.id,
                category=ObservationCategory.ASSESSMENT,
                code=loinc_codes.get("consciousness").loinc,
                name="consciousness",
                value_text=checked.news2_inputs["consciousness"],
                effective_at=effective_at,
                received_at=now,
                source=source,
                entered_by_user_id=entered_by_user_id,
                generator_run_id=generator_run_id,
                flags=flags_by_key.get("consciousness", []),
                panel_id=panel_id,
                fhir_json=fhir_json,
            )
        )

    db.add_all(rows)
    db.flush()
    news2 = _news2_breakdown(checked, supplemental_oxygen=payload.supplemental_oxygen)
    return rows, news2


def save_labs(
    db: Session,
    *,
    patient,
    results: list[LabResultIn],
    entered_by_user_id: uuid.UUID | None,
    performer_id: str | None = None,
) -> list[Observation]:
    """Each lab result validates and dedupes independently (unlike a vitals
    panel, labs don't share one measured_at), but every row created by one
    call still shares a panel_id."""
    validators.check_not_discharged(patient.status.value)
    now = datetime.now(UTC)
    panel_id = uuid.uuid4()
    rows: list[Observation] = []

    for item in results:
        measurement = validators.require_known_key(item.name)
        effective_at = item.measured_at or now
        validators.check_not_future(effective_at, now=now)
        validators.check_not_before_admission(effective_at, admitted_at=patient.admitted_at)
        value, unit = validators.convert_and_check_impossible(item.name, item.value, item.unit)
        flags, _label = validators.classify_reading(item.name, value)

        duplicate = (
            db.query(Observation.id)
            .filter(
                Observation.patient_id == patient.id,
                Observation.code == measurement.loinc,
                Observation.effective_at == effective_at,
                Observation.source == ObservationSource.MANUAL,
            )
            .first()
        )
        if duplicate is not None:
            validators.raise_duplicate()

        fhir_json = converters.observation_to_fhir(
            patient_id=str(patient.id), key=item.name, value=value, effective_at=effective_at,
            performer_id=performer_id,
        )
        rows.append(
            Observation(
                patient_id=patient.id,
                category=measurement.category,
                code=measurement.loinc,
                name=item.name,
                value_num=value,
                unit=unit,
                effective_at=effective_at,
                received_at=now,
                source=ObservationSource.MANUAL,
                entered_by_user_id=entered_by_user_id,
                flags=flags,
                panel_id=panel_id,
                fhir_json=fhir_json,
            )
        )

    db.add_all(rows)
    db.flush()
    return rows


def save_generator_value(
    db: Session,
    *,
    patient,
    generator_run_id: uuid.UUID,
    key: str,
    value: float | str,
    effective_at: datetime,
    panel_id: uuid.UUID,
) -> Observation | None:
    """One generator-produced reading, through the same validation path as
    everything else. Returns None (skips, doesn't raise) on a duplicate -
    a long deterministic run hitting the same (patient, code,
    effective_at) twice is a generator quirk, not a reason to crash the
    whole run."""
    measurement = validators.require_known_key(key)
    now = datetime.now(UTC)

    value_num: float | None = None
    value_text: str | None = None
    unit: str | None = None
    flags: list[str] = []
    if isinstance(value, str):
        value_text = value
        flags, _label = validators.classify_consciousness(value)
    else:
        value_num, unit = validators.convert_and_check_impossible(key, value, measurement.unit)
        flags, _label = validators.classify_reading(key, value_num)

    duplicate = (
        db.query(Observation.id)
        .filter(
            Observation.patient_id == patient.id, Observation.code == measurement.loinc,
            Observation.effective_at == effective_at, Observation.source == ObservationSource.GENERATOR,
        )
        .first()
    )
    if duplicate is not None:
        return None

    fhir_json = converters.observation_to_fhir(
        patient_id=str(patient.id), key=key, value=value_num, value_text=value_text,
        effective_at=effective_at,
    )
    row = Observation(
        patient_id=patient.id, category=measurement.category, code=measurement.loinc, name=key,
        value_num=value_num, value_text=value_text, unit=unit, effective_at=effective_at,
        received_at=now, source=ObservationSource.GENERATOR, generator_run_id=generator_run_id,
        flags=flags, panel_id=panel_id, fhir_json=fhir_json,
    )
    db.add(row)
    db.flush()
    return row


def save_fhir_fields(
    db: Session,
    *,
    patient,
    fields: list[dict],
    fhir_json: dict,
    source: ObservationSource,
    entered_by_user_id: uuid.UUID | None = None,
) -> list[Observation]:
    """Persists the normalised field dicts fhir/converters.fhir_to_observation
    returned from one incoming FHIR Observation/BP-panel resource -
    re-validated the same way a manual reading is (impossible range,
    timing, duplicates) since FHIR input is no more trustworthy than a
    form post. `fhir_json` is the resource exactly as received, stored on
    every resulting row (a BP panel's two rows both point at the one
    panel resource that produced them)."""
    validators.check_not_discharged(patient.status.value)
    now = datetime.now(UTC)
    panel_id = uuid.uuid4()
    rows: list[Observation] = []

    for item in fields:
        measurement = validators.require_known_key(item["key"])
        effective_at = item["effective_at"]
        validators.check_not_future(effective_at, now=now)

        value_num = None
        value_text = item.get("value_text")
        unit = None
        flags: list[str] = []
        if "value" in item:
            value_num, unit = validators.convert_and_check_impossible(
                item["key"], item["value"], item.get("unit") or measurement.unit
            )
            flags, _label = validators.classify_reading(item["key"], value_num)
        elif value_text is not None:
            flags, _label = validators.classify_consciousness(value_text)

        duplicate = (
            db.query(Observation.id)
            .filter(
                Observation.patient_id == patient.id, Observation.code == measurement.loinc,
                Observation.effective_at == effective_at, Observation.source == source,
            )
            .first()
        )
        if duplicate is not None:
            validators.raise_duplicate()

        rows.append(
            Observation(
                patient_id=patient.id, category=measurement.category, code=measurement.loinc,
                name=item["key"], value_num=value_num, value_text=value_text, unit=unit,
                effective_at=effective_at, received_at=now, source=source,
                entered_by_user_id=entered_by_user_id, flags=flags, panel_id=panel_id,
                fhir_json=fhir_json,
            )
        )

    db.add_all(rows)
    db.flush()
    return rows
