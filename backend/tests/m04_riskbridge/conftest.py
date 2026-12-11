"""Re-exports the portal patient fixtures from m07's test suite, since
safety_check is exercised through a patient's medicine list and pytest
doesn't auto-discover fixtures across sibling test directories.

Belongs to: Module 4 RiskBridge (test infrastructure).
"""

from tests.m07_patient_portal.conftest import owner_patient, owner_user  # noqa: F401
