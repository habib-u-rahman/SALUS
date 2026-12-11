"""Shared fixtures for Module 1 (and the minimal Module 8 patient/bed
slice) tests: a doctor/nurse/patient/admin in a shared ward, a bed, and
an admitted patient, plus a header() helper so a test can authenticate as
any of them without a real login round-trip.

Belongs to: Module 1 Data Intake (test infrastructure).
"""

import uuid
from datetime import UTC, datetime

import pytest

from app.modules.m08_dashboard.models.patient import Bed, Patient, PatientSex
from app.modules.m09_auth_rbac.models.enums import Gender, LicenceType, UserRole, UserStatus
from app.modules.m09_auth_rbac.models.patient_profile import PatientProfile
from app.modules.m09_auth_rbac.models.staff_profile import StaffProfile
from app.modules.m09_auth_rbac.models.user import User
from app.modules.m09_auth_rbac.security import create_access_token, hash_password

_counter = {"n": 0}


def _unique(prefix: str) -> str:
    _counter["n"] += 1
    return f"{prefix}{_counter['n']}"


def _make_user(db_session, *, role: UserRole, status: UserStatus = UserStatus.ACTIVE) -> User:
    user = User(
        full_name=_unique("Test User "),
        email=f"{_unique('user')}@example.com",
        mobile_number=f"+9230099{_counter['n']:05d}",
        password_hash=hash_password("Str0ng!Pass"),
        role=role,
        status=status,
        email_verified_at=datetime.now(UTC),
    )
    db_session.add(user)
    db_session.flush()
    return user


@pytest.fixture
def doctor_user(db_session, ward) -> User:
    user = _make_user(db_session, role=UserRole.DOCTOR)
    db_session.add(
        StaffProfile(
            user_id=user.id, licence_type=LicenceType.PMDC, licence_number=_unique("1111-P"),
            ward_id=ward.id, checks={},
        )
    )
    db_session.flush()
    return user


@pytest.fixture
def nurse_user(db_session, ward) -> User:
    user = _make_user(db_session, role=UserRole.NURSE)
    db_session.add(
        StaffProfile(
            user_id=user.id, licence_type=LicenceType.STAFF_ID, licence_number=_unique("N-2"),
            ward_id=ward.id, checks={},
        )
    )
    db_session.flush()
    return user


@pytest.fixture
def other_ward_nurse_user(db_session, db_session_ward_factory) -> User:
    other_ward = db_session_ward_factory()
    user = _make_user(db_session, role=UserRole.NURSE)
    db_session.add(
        StaffProfile(
            user_id=user.id, licence_type=LicenceType.STAFF_ID, licence_number=_unique("N-9"),
            ward_id=other_ward.id, checks={},
        )
    )
    db_session.flush()
    return user


@pytest.fixture
def db_session_ward_factory(db_session):
    from app.modules.m08_dashboard.models.ward import Ward, WardKind

    def _factory():
        w = Ward(name=_unique("Other Ward "), code="O", kind=WardKind.WARD, is_active=True)
        db_session.add(w)
        db_session.flush()
        return w

    return _factory


@pytest.fixture
def admin_user(db_session) -> User:
    return _make_user(db_session, role=UserRole.ADMIN)


@pytest.fixture
def patient_user(db_session) -> User:
    user = _make_user(db_session, role=UserRole.PATIENT)
    db_session.add(
        PatientProfile(user_id=user.id, date_of_birth=datetime(1990, 1, 1).date(), gender=Gender.MALE)
    )
    db_session.flush()
    return user


@pytest.fixture
def bed(db_session, ward) -> Bed:
    row = Bed(ward_id=ward.id, label=_unique("Bed "))
    db_session.add(row)
    db_session.flush()
    return row


@pytest.fixture
def admitted_patient(db_session, ward, bed, doctor_user) -> Patient:
    from datetime import date

    patient = Patient(
        mrn=_unique("SAL-"), full_name="Test Patient", date_of_birth=date(1970, 1, 1),
        sex=PatientSex.MALE, ward_id=ward.id, bed_id=bed.id, admitted_at=datetime.now(UTC),
        attending_doctor_id=doctor_user.id,
    )
    bed.is_occupied = True
    db_session.add(patient)
    db_session.flush()
    return patient


def headers(user: User) -> dict[str, str]:
    token, _ = create_access_token(str(user.id), user.role.value)
    return {"Authorization": f"Bearer {token}"}


def random_uuid() -> str:
    return str(uuid.uuid4())
