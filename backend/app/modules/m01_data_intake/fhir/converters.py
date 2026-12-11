"""Converts between our internal reading/allergy fields and FHIR R5
resources (fhir.resources package), so every accepted record can be
stored as both normalised columns (fast queries) and the original FHIR
JSON (fhir_json - interoperability, and what the /fhir API returns).

Belongs to: Module 1 Data Intake.
"""

from datetime import UTC, datetime
from typing import Any

from fhir.resources.allergyintolerance import AllergyIntolerance, AllergyIntoleranceReaction
from fhir.resources.codeableconcept import CodeableConcept
from fhir.resources.codeablereference import CodeableReference
from fhir.resources.coding import Coding
from fhir.resources.humanname import HumanName
from fhir.resources.observation import Observation, ObservationComponent
from fhir.resources.patient import Patient as FhirPatient
from fhir.resources.quantity import Quantity
from fhir.resources.reference import Reference
from pydantic import ValidationError

from app.core.errors import AppError
from app.modules.m01_data_intake.fhir import loinc_codes
from app.modules.m01_data_intake.models.enums import ObservationCategory

LOINC_SYSTEM = "http://loinc.org"
OBSERVATION_CATEGORY_SYSTEM = "http://terminology.hl7.org/CodeSystem/observation-category"
UCUM_SYSTEM = "http://unitsofmeasure.org"

_CATEGORY_CODE = {
    ObservationCategory.VITAL_SIGNS: "vital-signs",
    ObservationCategory.LABORATORY: "laboratory",
    ObservationCategory.ASSESSMENT: "survey",
}
BP_PANEL_LOINC = "85354-9"


def _iso(dt: datetime) -> str:
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.isoformat()


def _coding(system: str, code: str, display: str | None = None) -> Coding:
    return Coding(system=system, code=code, display=display)


def _category_concept(category: ObservationCategory) -> CodeableConcept:
    return CodeableConcept(coding=[_coding(OBSERVATION_CATEGORY_SYSTEM, _CATEGORY_CODE[category])])


def _quantity(value: float, unit: str) -> Quantity:
    return Quantity(value=value, unit=unit, system=UCUM_SYSTEM, code=unit)


def observation_to_fhir(
    *,
    patient_id: str,
    key: str,
    value: float | None = None,
    value_text: str | None = None,
    unit: str | None = None,
    effective_at: datetime,
    status: str = "final",
    performer_id: str | None = None,
) -> dict[str, Any]:
    """A single-component Observation (anything except the BP pair - see
    bp_panel_to_fhir for that). Returns the resource as a plain dict,
    ready to store in observations.fhir_json."""
    measurement = loinc_codes.get(key)
    if measurement is None:
        raise ValueError(f"unknown measurement key: {key}")

    obs = Observation.model_construct(
        status=status,
        code=CodeableConcept(coding=[_coding(LOINC_SYSTEM, measurement.loinc, measurement.display)]),
        category=[_category_concept(measurement.category)],
        subject=Reference(reference=f"Patient/{patient_id}"),
        effectiveDateTime=_iso(effective_at),
        performer=[Reference(reference=f"Practitioner/{performer_id}")] if performer_id else None,
    )
    if value is not None:
        obs.valueQuantity = _quantity(value, unit or measurement.unit)
    elif value_text is not None:
        obs.valueString = value_text
    return obs.model_dump(mode="json", exclude_none=True)


def bp_panel_to_fhir(
    *,
    patient_id: str,
    systolic: float,
    diastolic: float,
    unit: str = "mm[Hg]",
    effective_at: datetime,
    status: str = "final",
    performer_id: str | None = None,
) -> dict[str, Any]:
    """The FHIR blood-pressure panel: one Observation (LOINC 85354-9) with
    systolic (8480-6) and diastolic (8462-4) as components."""
    obs = Observation.model_construct(
        status=status,
        code=CodeableConcept(
            coding=[_coding(LOINC_SYSTEM, BP_PANEL_LOINC, "Blood pressure panel")]
        ),
        category=[_category_concept(ObservationCategory.VITAL_SIGNS)],
        subject=Reference(reference=f"Patient/{patient_id}"),
        effectiveDateTime=_iso(effective_at),
        performer=[Reference(reference=f"Practitioner/{performer_id}")] if performer_id else None,
        component=[
            ObservationComponent(
                code=CodeableConcept(
                    coding=[_coding(LOINC_SYSTEM, "8480-6", "Systolic blood pressure")]
                ),
                valueQuantity=_quantity(systolic, unit),
            ),
            ObservationComponent(
                code=CodeableConcept(
                    coding=[_coding(LOINC_SYSTEM, "8462-4", "Diastolic blood pressure")]
                ),
                valueQuantity=_quantity(diastolic, unit),
            ),
        ],
    )
    return obs.model_dump(mode="json", exclude_none=True)


def _parse_observation(resource: Observation) -> list[dict[str, Any]]:
    effective = resource.effectiveDateTime
    if effective is None:
        raise AppError("invalid_fhir", "Observation.effectiveDateTime is required.", 422)
    effective_at = effective if isinstance(effective, datetime) else datetime.fromisoformat(str(effective))

    def _one(code_concept: CodeableConcept, value) -> dict[str, Any] | None:
        coding = next((c for c in (code_concept.coding or []) if c.system == LOINC_SYSTEM), None)
        if coding is None:
            return None
        measurement = loinc_codes.by_code(coding.code)
        if measurement is None:
            return None
        field: dict[str, Any] = {
            "key": measurement.key,
            "code": measurement.loinc,
            "category": measurement.category,
            "effective_at": effective_at,
            "status": resource.status,
        }
        if value is not None and value.value is not None:
            field["value"] = float(value.value)
            field["unit"] = value.unit or measurement.unit
        return field

    results: list[dict[str, Any]] = []
    if resource.component:
        for component in resource.component:
            parsed = _one(component.code, component.valueQuantity)
            if parsed:
                results.append(parsed)
    else:
        if resource.valueString is not None:
            coding = next(
                (c for c in (resource.code.coding or []) if c.system == LOINC_SYSTEM), None
            )
            measurement = loinc_codes.by_code(coding.code) if coding else None
            if measurement:
                results.append(
                    {
                        "key": measurement.key,
                        "code": measurement.loinc,
                        "category": measurement.category,
                        "effective_at": effective_at,
                        "status": resource.status,
                        "value_text": resource.valueString,
                    }
                )
        else:
            parsed = _one(resource.code, resource.valueQuantity)
            if parsed:
                results.append(parsed)

    if not results:
        raise AppError(
            "unknown_measurement", "No recognised LOINC code found on this Observation.", 422
        )
    return results


def fhir_to_observation(fhir_resource: dict[str, Any]) -> list[dict[str, Any]]:
    """Parses a FHIR Observation JSON (single or the BP panel, both
    accepted) into our normalised field dicts - one per measurement.
    Raises AppError('invalid_fhir', ..., 422) on malformed input."""
    try:
        resource = Observation.model_validate(fhir_resource)
    except ValidationError as exc:
        raise AppError("invalid_fhir", f"Invalid FHIR Observation: {exc}", 422) from exc
    return _parse_observation(resource)


def patient_to_fhir(*, patient_id: str, full_name: str, date_of_birth, sex: str) -> dict[str, Any]:
    gender_map = {"male": "male", "female": "female", "other": "other"}
    patient = FhirPatient.model_construct(
        id=str(patient_id),
        name=[HumanName(text=full_name)],
        birthDate=date_of_birth.isoformat() if hasattr(date_of_birth, "isoformat") else date_of_birth,
        gender=gender_map.get(sex, "unknown"),
    )
    return patient.model_dump(mode="json", exclude_none=True)


def allergy_to_fhir(
    *,
    patient_id: str,
    substance: str,
    status: str = "active",
    reaction: str | None = None,
    severity: str | None = None,
    recorded_at: datetime,
    rxcui: str | None = None,
) -> dict[str, Any]:
    substance_coding = (
        [_coding("http://www.nlm.nih.gov/research/umls/rxnorm", rxcui, substance)]
        if rxcui
        else [_coding("text-only", substance, substance)]
    )
    allergy = AllergyIntolerance.model_construct(
        clinicalStatus=CodeableConcept(
            coding=[_coding("http://terminology.hl7.org/CodeSystem/allergyintolerance-clinical", status)]
        ),
        code=CodeableConcept(coding=substance_coding, text=substance),
        patient=Reference(reference=f"Patient/{patient_id}"),
        recordedDate=_iso(recorded_at),
        reaction=(
            [
                AllergyIntoleranceReaction(
                    manifestation=[CodeableReference(concept=CodeableConcept(text=reaction))],
                    severity=severity,
                )
            ]
            if reaction
            else None
        ),
    )
    return allergy.model_dump(mode="json", exclude_none=True)


def fhir_to_allergy(fhir_resource: dict[str, Any]) -> dict[str, Any]:
    try:
        resource = AllergyIntolerance.model_validate(fhir_resource)
    except ValidationError as exc:
        raise AppError("invalid_fhir", f"Invalid FHIR AllergyIntolerance: {exc}", 422) from exc

    substance = (resource.code.text if resource.code else None) or (
        resource.code.coding[0].display if resource.code and resource.code.coding else "unknown"
    )
    status = None
    if resource.clinicalStatus and resource.clinicalStatus.coding:
        status = resource.clinicalStatus.coding[0].code
    reaction_text = None
    severity = None
    if resource.reaction:
        first = resource.reaction[0]
        severity = first.severity
        if first.manifestation:
            concept = first.manifestation[0].concept
            reaction_text = concept.text if concept else None

    return {
        "substance": substance,
        "status": status or "active",
        "reaction": reaction_text,
        "severity": severity,
        "recorded_at": resource.recordedDate,
    }
