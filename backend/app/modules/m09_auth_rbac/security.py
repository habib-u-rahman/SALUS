"""Password hashing (bcrypt) and JWT access + refresh token creation/verification.

Belongs to: Module 9 Login & Role-Based Access.
"""

import hashlib
import hmac
import secrets
import uuid
from datetime import UTC, datetime, timedelta
from typing import Literal

import bcrypt
import jwt

from app.core.config import settings

BCRYPT_ROUNDS = 12

TokenType = Literal["access", "refresh"]


def hash_password(password: str) -> str:
    salt = bcrypt.gensalt(rounds=BCRYPT_ROUNDS)
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))
    except ValueError:
        return False


def hash_token(raw_token: str) -> str:
    """SHA-256 hex digest used for codes and refresh/reset tokens - we only
    ever store this, never the raw value, so a leaked database row can't be
    replayed."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def constant_time_equals(a: str, b: str) -> bool:
    return hmac.compare_digest(a, b)


def generate_email_code() -> str:
    """A 6-digit numeric code, zero-padded (secrets.randbelow is CSPRNG)."""
    return f"{secrets.randbelow(1_000_000):06d}"


def generate_opaque_token() -> str:
    """URL-safe random token for refresh tokens and password-reset links."""
    return secrets.token_urlsafe(32)


def create_access_token(subject: str, role: str) -> tuple[str, int]:
    """Returns (token, expires_in_seconds)."""
    now = datetime.now(UTC)
    expires_in = settings.ACCESS_TOKEN_MINUTES * 60
    payload = {
        "sub": subject,
        "role": role,
        "type": "access",
        "jti": str(uuid.uuid4()),
        "iat": now,
        "exp": now + timedelta(seconds=expires_in),
    }
    token = jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)
    return token, expires_in


def create_refresh_token_value() -> str:
    """The raw refresh token value handed to the client. The database only
    ever stores hash_token(this) - see models/refresh_token.py."""
    return generate_opaque_token()


def decode_token(token: str, expected_type: TokenType = "access") -> dict:
    """Decode + verify a JWT, checking exp and the expected `type` claim.

    Raises jwt.PyJWTError (or subclasses) on any failure - callers decide
    how to turn that into an HTTP response.
    """
    payload = jwt.decode(
        token,
        settings.JWT_SECRET,
        algorithms=[settings.JWT_ALGORITHM],
        options={"require": ["exp", "iat", "sub", "type"]},
    )
    if payload.get("type") != expected_type:
        raise jwt.InvalidTokenError(f"expected token type '{expected_type}'")
    return payload
