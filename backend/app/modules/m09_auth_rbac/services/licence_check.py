"""Checks a doctor's PMDC number or a nurse's PNC number before an admin
approves the account. For the academic demo this may just validate the
format, not call a real registry API.

Belongs to: Module 9 Login & Role-Based Access.
"""


def check_licence(role: str, licence_number: str) -> bool:
    """TODO: validate the licence number format/checksum for the given role."""
