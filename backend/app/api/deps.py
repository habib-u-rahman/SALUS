"""Shared FastAPI dependencies used across every module's routes: the
database session and the current authenticated user. Re-exported here so
route modules depend on app.api.deps rather than reaching into app.db or
app.modules.m09_auth_rbac directly.

Belongs to: shared infrastructure (app/api), built on top of Module 9
Login & Role-Based Access.
"""

from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer

from app.db.session import get_db  # noqa: F401  (re-exported for route modules)

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login", auto_error=False)


def get_current_user(token: str | None = Depends(oauth2_scheme)):
    """TODO: decode the JWT (app.modules.m09_auth_rbac.security.decode_token),
    load the User by subject, and raise 401 if missing/invalid/suspended.
    """
