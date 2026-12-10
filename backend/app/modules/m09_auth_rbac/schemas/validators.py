"""Reusable field-level validation helpers shared by the registration,
login, and password-change/reset schemas, so the password/name/mobile
rules are defined exactly once (Part C of the Module 9 spec).

Belongs to: Module 9 Login & Role-Based Access.
"""

import re
from datetime import date

FULL_NAME_PATTERN = re.compile(r"^[A-Za-z][A-Za-z.\- ]{0,118}[A-Za-z.]$")
PMDC_PATTERN = re.compile(r"^\d{3,6}-[A-Z]{1,2}$")
STAFF_ID_PATTERN = re.compile(r"^[A-Z]{1,3}-\d{3,6}$")
MOBILE_DIGITS_PATTERN = re.compile(r"^3\d{9}$")


def validate_full_name(value: str) -> str:
    cleaned = " ".join(value.strip().split())
    if len(cleaned) < 2 or len(cleaned) > 120 or not FULL_NAME_PATTERN.match(cleaned):
        raise ValueError(
            "Full name must be 2-120 characters, using only letters, spaces, dots and hyphens."
        )
    return cleaned


def normalize_mobile_number(value: str) -> str:
    """Accepts "03XX XXXXXXX", "03XXXXXXXXX", or "+923XXXXXXXXX" and
    normalises every valid form to "+923XXXXXXXXX"."""
    digits = re.sub(r"[^\d+]", "", value)
    if digits.startswith("+92"):
        rest = digits[3:]
    elif digits.startswith("0092"):
        rest = digits[4:]
    elif digits.startswith("92") and len(digits) == 12:
        rest = digits[2:]
    elif digits.startswith("0"):
        rest = digits[1:]
    else:
        rest = digits
    if not MOBILE_DIGITS_PATTERN.match(rest):
        raise ValueError(
            'Enter a valid mobile number, e.g. "03XX XXXXXXX" or "+923XXXXXXXXX".'
        )
    return f"+92{rest}"


def validate_pmdc_number(value: str) -> str:
    cleaned = value.strip().upper()
    if not PMDC_PATTERN.match(cleaned):
        raise ValueError('Enter a valid PMDC number, e.g. "12345-P".')
    return cleaned


def validate_staff_id(value: str) -> str:
    cleaned = value.strip().upper()
    if not STAFF_ID_PATTERN.match(cleaned):
        raise ValueError('Enter a valid Staff ID, e.g. "N-2290".')
    return cleaned


def validate_date_of_birth(value: date) -> date:
    today = date.today()
    if value > today:
        raise ValueError("Date of birth cannot be in the future.")
    age = (today - value).days / 365.25
    if age > 120:
        raise ValueError("Enter a valid date of birth.")
    return value


def validate_password_strength(password: str, email_local_part: str | None = None) -> str:
    if len(password) < 8 or len(password) > 128:
        raise ValueError("Password must be 8-128 characters long.")
    if not re.search(r"[A-Za-z]", password):
        raise ValueError("Password must contain at least one letter.")
    if not re.search(r"\d", password):
        raise ValueError("Password must contain at least one number.")
    if not re.search(r"[^A-Za-z0-9]", password):
        raise ValueError("Password must contain at least one symbol.")
    # Skip for very short local parts (e.g. "a@example.com") - almost any
    # password trivially "contains" a 1-2 character substring, making the
    # check meaningless noise rather than a real safeguard.
    if email_local_part and len(email_local_part) >= 3 and email_local_part.lower() in password.lower():
        raise ValueError("Password must not contain your email address.")
    return password
