"""Authenticates a WebSocket connection by validating the JWT access token
passed as a query parameter (WebSocket requests can't carry an
Authorization header), before ConnectionManager.connect() registers it.

Belongs to: Module 8 Doctor & Nurse Dashboard.
"""

from fastapi import WebSocket


async def authenticate_websocket(websocket: WebSocket):
    """TODO: read `token` from websocket.query_params, decode it with
    app.modules.m09_auth_rbac.security.decode_token, and return the user
    (or close the socket with a policy-violation code if invalid)."""
