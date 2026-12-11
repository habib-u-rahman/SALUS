"""Re-exports the ward/bed/patient/staff fixtures from
tests/m01_data_intake/conftest.py so this directory's tests (patients/
beds, the minimal Module 8 slice Module 1 needed) can use them too -
pytest only auto-discovers fixtures from a conftest.py in the same or a
parent directory, not a sibling one.

Belongs to: Module 8 Doctor & Nurse Dashboard (test infrastructure).
"""

from tests.m01_data_intake.conftest import (  # noqa: F401
    admin_user,
    admitted_patient,
    bed,
    db_session_ward_factory,
    doctor_user,
    nurse_user,
    other_ward_nurse_user,
    patient_user,
)
