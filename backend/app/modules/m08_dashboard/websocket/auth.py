"""Authenticates a WebSocket connection by validating the JWT access token
passed as the `token` query parameter (browsers cannot send an
Authorization header on a WebSocket), then works out which patients the
user may receive events about.

Belongs to: Module 8 Doctor & Nurse Dashboard.
"""

import uuid

import jwt
from fastapi import WebSocket

from app.db.session import get_db
from app.modules.m08_dashboard.services.access import visible_patient_ids
from app.modules.m08_dashboard.websocket.manager import Client
from app.modules.m09_auth_rbac.models.enums import UserStatus
from app.modules.m09_auth_rbac.models.user import User
from app.modules.m09_auth_rbac.security import decode_token

# RFC 6455 "policy violation" - the client should not retry with the same token.
POLICY_VIOLATION = 1008


async def authenticate_websocket(websocket: WebSocket) -> Client | None:
    """Return a Client for a valid, active user, or None (caller closes)."""
    token = websocket.query_params.get("token")
    if not token:
        return None
    try:
        payload = decode_token(token, expected_type="access")
        user_id = uuid.UUID(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        return None

    # Resolve get_db through the app's dependency overrides (as HTTP routes
    # do) and release the session straight away - the socket may stay open
    # for hours and must not hold a database connection.
    provider = websocket.app.dependency_overrides.get(get_db, get_db)
    sessions = provider()
    db = next(sessions)
    try:
        user = db.get(User, user_id)
        if user is None or user.status != UserStatus.ACTIVE:
            return None
        if user.password_changed_at is not None:
            issued_at = payload.get("iat")
            if issued_at is not None and issued_at < int(user.password_changed_at.timestamp()):
                return None
        ward_id = user.staff_profile.ward_id if user.staff_profile else None
        patient_ids = (
            visible_patient_ids(db, user) if user.role.value in ("doctor", "nurse", "patient") else set()
        )
        return Client(
            websocket=websocket,
            user_id=user.id,
            role=user.role.value,
            ward_id=ward_id,
            patient_ids=patient_ids,
        )
    finally:
        sessions.close()
