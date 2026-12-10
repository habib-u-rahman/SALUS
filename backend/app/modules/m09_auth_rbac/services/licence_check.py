"""Checks a doctor's PMDC number or a nurse's Staff ID before an admin
approves the account. A real PMDC/PNC registry lookup API is not
available for this academic demo, so this only validates the format;
the admin confirms the licence manually on the review screen (Figma 33).
Kept as its own function so a real lookup can be plugged in later
without touching routes/services that call it.

Belongs to: Module 9 Login & Role-Based Access.
"""

from app.modules.m09_auth_rbac.models.enums import LicenceType
from app.modules.m09_auth_rbac.schemas.validators import PMDC_PATTERN, STAFF_ID_PATTERN


def check_licence(licence_type: LicenceType | str, licence_number: str) -> bool:
    """Validate the licence number format for the given licence type."""
    licence_type = licence_type if isinstance(licence_type, LicenceType) else LicenceType(licence_type)
    cleaned = licence_number.strip().upper()
    if licence_type == LicenceType.PMDC:
        return bool(PMDC_PATTERN.match(cleaned))
    return bool(STAFF_ID_PATTERN.match(cleaned))


def licence_check_detail(licence_type: LicenceType | str) -> str:
    licence_type = licence_type if isinstance(licence_type, LicenceType) else LicenceType(licence_type)
    return "PMDC format valid" if licence_type == LicenceType.PMDC else "Staff ID format valid"
