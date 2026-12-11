"""Shared fixtures for Module 7 Patient Portal tests: a patient with their
own portal Patient record, a second patient to use as a family member,
and a helper to add a medicine directly (bypassing the API) for tests
that need one already in place.

Belongs to: Module 7 Patient Portal (test infrastructure).
"""

from datetime import UTC, date, datetime

import pytest

from app.modules.m04_riskbridge.models.medication import (
    Medication,
    MedicationFrequency,
    MedicationStatus,
    MedicationTiming,
    PrescriberType,
)
from app.modules.m08_dashboard.services.patients import get_or_create_portal_patient
from tests.m01_data_intake.conftest import _make_user, doctor_user, headers, random_uuid  # noqa: F401


@pytest.fixture
def owner_user(db_session):
    """The portal patient under test - "me" in every /portal/... route."""
    from app.modules.m09_auth_rbac.models.enums import Gender, UserRole
    from app.modules.m09_auth_rbac.models.patient_profile import PatientProfile

    user = _make_user(db_session, role=UserRole.PATIENT)
    db_session.add(PatientProfile(user_id=user.id, date_of_birth=date(1988, 4, 2), gender=Gender.FEMALE))
    db_session.flush()
    return user


@pytest.fixture
def owner_patient(db_session, owner_user):
    return get_or_create_portal_patient(db_session, owner_user)


@pytest.fixture
def family_user(db_session):
    """A second patient user - used as the "family member" side of
    family-link tests."""
    from app.modules.m09_auth_rbac.models.enums import Gender, UserRole
    from app.modules.m09_auth_rbac.models.patient_profile import PatientProfile

    user = _make_user(db_session, role=UserRole.PATIENT)
    db_session.add(PatientProfile(user_id=user.id, date_of_birth=date(1952, 1, 10), gender=Gender.MALE))
    db_session.flush()
    return user


@pytest.fixture
def family_patient(db_session, family_user):
    return get_or_create_portal_patient(db_session, family_user)


def add_medicine(
    db_session, patient, added_by, *, brand_name="Panadol", generic_name="paracetamol", strength="500 mg",
    form="tablet", dose_text="1 tablet", frequency=MedicationFrequency.ONCE_DAILY,
    timing=MedicationTiming.ANY, prescriber_type=PrescriberType.SELF, prescriber_user_id=None,
    status=MedicationStatus.ACTIVE,
) -> Medication:
    medication = Medication(
        patient_id=patient.id, brand_name=brand_name, generic_name=generic_name, strength=strength,
        form=form, dose_text=dose_text, frequency=frequency, timing=timing, prescriber_type=prescriber_type,
        prescriber_user_id=prescriber_user_id, start_date=date.today(), status=status,
        added_by_user_id=added_by.id,
    )
    db_session.add(medication)
    db_session.flush()
    return medication


def active_family_link(db_session, *, owner, patient, can_view_medicines=True, can_get_reminders=False):
    from app.modules.m07_patient_portal.models.family_link import (
        FamilyLink,
        FamilyLinkStatus,
        FamilyRelationship,
    )

    link = FamilyLink(
        owner_user_id=owner.id, patient_id=patient.id, relationship_=FamilyRelationship.FATHER,
        can_view_medicines=can_view_medicines, can_get_reminders=can_get_reminders,
        status=FamilyLinkStatus.ACTIVE, accepted_at=datetime.now(UTC),
    )
    db_session.add(link)
    db_session.flush()
    return link
