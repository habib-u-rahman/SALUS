"""Python enums backing the Postgres enum columns on users/staff_profiles -
kept separate from user.py/staff_profile.py so schemas and services can
import just the enum without pulling in the mapped classes.

Belongs to: Module 9 Login & Role-Based Access.
"""

from enum import StrEnum


class UserRole(StrEnum):
    PATIENT = "patient"
    DOCTOR = "doctor"
    NURSE = "nurse"
    ADMIN = "admin"


class UserStatus(StrEnum):
    PENDING_VERIFICATION = "pending_verification"
    PENDING_APPROVAL = "pending_approval"
    NEEDS_INFO = "needs_info"
    ACTIVE = "active"
    REJECTED = "rejected"
    SUSPENDED = "suspended"


class Gender(StrEnum):
    MALE = "male"
    FEMALE = "female"
    OTHER = "other"
    PREFER_NOT_TO_SAY = "prefer_not_to_say"


class LicenceType(StrEnum):
    PMDC = "pmdc"
    STAFF_ID = "staff_id"


class EmailCodePurpose(StrEnum):
    VERIFY_EMAIL = "verify_email"
