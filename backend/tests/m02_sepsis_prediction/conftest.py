"""Re-exports the ward/bed/patient/staff fixtures from
tests/m01_data_intake/conftest.py so this directory's tests can use them
(pytest only discovers fixtures from the same or a parent directory).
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
