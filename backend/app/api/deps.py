"""Shared FastAPI dependencies used across every module's routes: the
database session and the current authenticated user. Re-exported here so
route modules depend on app.api.deps rather than reaching into app.db or
app.modules.m09_auth_rbac directly.

Belongs to: shared infrastructure (app/api), built on top of Module 9
Login & Role-Based Access.
"""

import uuid

import jwt
from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.db.session import get_db  # noqa: F401  (re-exported for route modules)
from app.modules.m09_auth_rbac.models.enums import UserStatus
from app.modules.m09_auth_rbac.models.user import User
from app.modules.m09_auth_rbac.security import decode_token

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/token", auto_error=False)

_INVALID_CREDENTIALS = AppError(
    code="invalid_credentials",
    message="Your session has expired. Please sign in again.",
    status_code=401,
)


def get_current_user(
    token: str | None = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Decode the access token, load the User by subject, and raise 401 if
    missing, invalid/expired, or issued before the user's last password
    change (so a stolen token stops working the moment the password is
    reset). Does NOT require status == active - callers that need an
    active account use get_current_active_user instead.
    """
    if token is None:
        raise _INVALID_CREDENTIALS
    try:
        payload = decode_token(token, expected_type="access")
    except jwt.PyJWTError as exc:
        raise _INVALID_CREDENTIALS from exc

    try:
        user_id = uuid.UUID(payload["sub"])
    except (KeyError, ValueError) as exc:
        raise _INVALID_CREDENTIALS from exc

    user = db.get(User, user_id)
    if user is None:
        raise _INVALID_CREDENTIALS

    if user.password_changed_at is not None:
        issued_at = payload.get("iat")
        # Compare whole seconds on both sides: `iat` is an integer-second
        # JWT claim, so comparing it against a sub-second-precision
        # password_changed_at would reject a token minted in the very
        # same second the password was changed, purely from truncation.
        if issued_at is not None and issued_at < int(user.password_changed_at.timestamp()):
            raise _INVALID_CREDENTIALS

    return user


def get_current_active_user(current_user: User = Depends(get_current_user)) -> User:
    """Same as get_current_user, but also requires status == active - the
    dependency most routes should actually use."""
    if current_user.status != UserStatus.ACTIVE:
        raise AppError(
            code="account_not_active",
            message="Your account is not active.",
            status_code=403,
        )
    return current_user
