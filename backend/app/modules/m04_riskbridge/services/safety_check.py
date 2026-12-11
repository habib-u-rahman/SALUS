"""Rechecks a patient's whole active medicine list: pairwise interactions
(services/interactions.py), duplicate ingredients, and allergy matches
(Module 1's patient_allergies) - opening, reopening, or resolving
MedicationWarning rows as needed, recomputing each medicine's
current_safety, and publishing "medications.changed" so Module 8's
dashboard (and, once it exists, Module 2/5) can react. Called after
every add, edit, or stop (Module 7's routes).

Belongs to: Module 4 RiskBridge (minimum slice for Module 7 Patient Portal).
"""

import uuid
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.core.events import publish
from app.modules.m01_data_intake.models.enums import AllergyStatus
from app.modules.m01_data_intake.models.patient_allergy import PatientAllergy
from app.modules.m04_riskbridge.models.medication import (
    Medication,
    MedicationSafety,
    MedicationStatus,
    MedicationWarning,
    WarningKind,
    WarningSeverity,
    WarningStatus,
)
from app.modules.m04_riskbridge.services.interactions import InteractionProvider, default_provider
from app.modules.m07_patient_portal.models.notification import Notification, NotificationKind

WarningKey = tuple[WarningKind, uuid.UUID, uuid.UUID | None]


def _ordered_pair(a: Medication, b: Medication) -> tuple[Medication, Medication]:
    return (a, b) if str(a.id) < str(b.id) else (b, a)


def _upsert_warning(
    db: Session,
    *,
    patient_id: uuid.UUID,
    medication_a_id: uuid.UUID,
    medication_b_id: uuid.UUID | None,
    kind: WarningKind,
    severity: WarningSeverity,
    title: str,
    what_it_means: str,
    what_you_can_do: list[str],
    get_help_if: str | None,
    sources: list[dict],
    now: datetime,
) -> tuple[MedicationWarning, bool]:
    """Returns (warning, is_newly_open) - is_newly_open is True both for a
    brand-new row and for one that was previously resolved and has now
    reappeared, since either way the patient hasn't seen this warning in
    its current form yet."""
    existing = (
        db.query(MedicationWarning)
        .filter(
            MedicationWarning.patient_id == patient_id,
            MedicationWarning.medication_a_id == medication_a_id,
            MedicationWarning.medication_b_id == medication_b_id,
            MedicationWarning.kind == kind,
        )
        .one_or_none()
    )
    was_open = existing is not None and existing.status in (WarningStatus.OPEN, WarningStatus.ACKNOWLEDGED)

    if existing is None:
        existing = MedicationWarning(
            patient_id=patient_id, medication_a_id=medication_a_id, medication_b_id=medication_b_id,
            kind=kind, severity=severity, title=title, what_it_means=what_it_means,
            what_you_can_do=what_you_can_do, get_help_if=get_help_if, sources=sources,
            status=WarningStatus.OPEN, checked_at=now,
        )
        db.add(existing)
    else:
        existing.severity = severity
        existing.title = title
        existing.what_it_means = what_it_means
        existing.what_you_can_do = what_you_can_do
        existing.get_help_if = get_help_if
        existing.sources = sources
        existing.checked_at = now
        if not was_open:
            existing.status = WarningStatus.OPEN
            existing.acknowledged_at = None

    return existing, not was_open


def recheck_patient_medicines(
    db: Session,
    patient_id: uuid.UUID,
    *,
    provider: InteractionProvider = default_provider,
) -> list[MedicationWarning]:
    from app.modules.m08_dashboard.models.patient import Patient

    now = datetime.now(UTC)
    meds = (
        db.query(Medication)
        .filter(Medication.patient_id == patient_id, Medication.status == MedicationStatus.ACTIVE)
        .all()
    )

    found_keys: set[WarningKey] = set()
    newly_open: list[MedicationWarning] = []

    # 1. Pairwise drug-drug interactions.
    for i, med_a in enumerate(meds):
        for med_b in meds[i + 1 :]:
            result = provider.check_pair(med_a.generic_name, med_b.generic_name)
            if result is None:
                continue
            first, second = _ordered_pair(med_a, med_b)
            found_keys.add((WarningKind.INTERACTION, first.id, second.id))
            try:
                severity = WarningSeverity(result.severity)
            except ValueError:
                severity = WarningSeverity.MODERATE
            warning, is_new = _upsert_warning(
                db, patient_id=patient_id, medication_a_id=first.id, medication_b_id=second.id,
                kind=WarningKind.INTERACTION, severity=severity,
                title=f"{first.brand_name} and {second.brand_name} may not be safe together",
                what_it_means=result.what_it_means, what_you_can_do=result.what_you_can_do,
                get_help_if=result.get_help_if, sources=result.sources, now=now,
            )
            if is_new:
                newly_open.append(warning)

    # 2. Duplicate ingredients (e.g. Panadol + Calpol, both paracetamol).
    by_generic: dict[str, list[Medication]] = {}
    for med in meds:
        by_generic.setdefault(med.generic_name.strip().lower(), []).append(med)
    for generic, group in by_generic.items():
        if len(group) < 2:
            continue
        for i, med_a in enumerate(group):
            for med_b in group[i + 1 :]:
                first, second = _ordered_pair(med_a, med_b)
                found_keys.add((WarningKind.DUPLICATE_INGREDIENT, first.id, second.id))
                warning, is_new = _upsert_warning(
                    db, patient_id=patient_id, medication_a_id=first.id, medication_b_id=second.id,
                    kind=WarningKind.DUPLICATE_INGREDIENT, severity=WarningSeverity.MODERATE,
                    title=f"{first.brand_name} and {second.brand_name} both contain {generic}",
                    what_it_means=(
                        f"{first.brand_name} and {second.brand_name} are different brand names for the "
                        f"same medicine ({generic}). Taking both means you may be taking more than "
                        "intended, which raises the risk of side effects."
                    ),
                    what_you_can_do=[
                        "Check with your doctor or pharmacist which one you actually need.",
                        "Do not take both at the same time without medical advice.",
                        "Keep only one of them in regular use once you've confirmed which.",
                    ],
                    get_help_if=None, sources=[], now=now,
                )
                if is_new:
                    newly_open.append(warning)

    # 3. Allergy matches (Module 1's patient_allergies).
    allergies = (
        db.query(PatientAllergy)
        .filter(PatientAllergy.patient_id == patient_id, PatientAllergy.status == AllergyStatus.ACTIVE)
        .all()
    )
    for allergy in allergies:
        substance = allergy.substance.strip().lower()
        if not substance:
            continue
        for med in meds:
            if substance in med.generic_name.lower() or substance in med.brand_name.lower():
                found_keys.add((WarningKind.ALLERGY, med.id, None))
                warning, is_new = _upsert_warning(
                    db, patient_id=patient_id, medication_a_id=med.id, medication_b_id=None,
                    kind=WarningKind.ALLERGY, severity=WarningSeverity.MAJOR,
                    title=f"{med.brand_name} contains something you are allergic to",
                    what_it_means=(
                        f"You have a recorded allergy to {allergy.substance}, and {med.brand_name} "
                        f"contains {med.generic_name}, which matches it."
                    ),
                    what_you_can_do=[
                        "Do not take this medicine.",
                        "Contact your doctor before your next dose.",
                        "Tell any new doctor or pharmacist about this allergy.",
                    ],
                    get_help_if="Get help immediately if you have already taken it and feel unwell.",
                    sources=[], now=now,
                )
                if is_new:
                    newly_open.append(warning)

    # Flush so the still_relevant query below sees every warning just
    # added/updated above - the app's sessions are autoflush=False, so
    # this would otherwise miss brand-new rows added in this same call.
    db.flush()

    # Resolve any previously open/acknowledged warning that no longer applies
    # (a medicine was stopped, an allergy was resolved, etc.).
    still_relevant = (
        db.query(MedicationWarning)
        .filter(
            MedicationWarning.patient_id == patient_id,
            MedicationWarning.status.in_([WarningStatus.OPEN, WarningStatus.ACKNOWLEDGED]),
        )
        .all()
    )
    for warning in still_relevant:
        key = (warning.kind, warning.medication_a_id, warning.medication_b_id)
        if key not in found_keys:
            warning.status = WarningStatus.RESOLVED

    # Recompute current_safety per active medicine from its own open
    # warnings. still_relevant (queried after the flush above) already
    # reflects every upsert above, including brand-new rows, so
    # newly_open doesn't need merging in separately here.
    open_by_medication: dict[uuid.UUID, list[MedicationWarning]] = {}
    for warning in still_relevant:
        if (warning.kind, warning.medication_a_id, warning.medication_b_id) not in found_keys:
            continue
        open_by_medication.setdefault(warning.medication_a_id, []).append(warning)
        if warning.medication_b_id:
            open_by_medication.setdefault(warning.medication_b_id, []).append(warning)

    for med in meds:
        warnings_for_med = open_by_medication.get(med.id, [])
        if any(w.severity == WarningSeverity.MAJOR for w in warnings_for_med):
            med.current_safety = MedicationSafety.UNSAFE
        elif warnings_for_med:
            med.current_safety = MedicationSafety.CHECK
        else:
            med.current_safety = MedicationSafety.SAFE

    db.flush()

    if newly_open:
        patient = db.get(Patient, patient_id)
        if patient is not None and patient.user_id is not None:
            for warning in newly_open:
                db.add(
                    Notification(
                        user_id=patient.user_id, kind=NotificationKind.WARNING_NEW,
                        title="New medicine warning", body=warning.title,
                        data={"warning_id": str(warning.id)},
                    )
                )
            db.flush()

    publish("medications.changed", {"patient_id": str(patient_id)})
    return newly_open
