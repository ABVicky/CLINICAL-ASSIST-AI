"""Local API authentication dependency.

Prevents exposing an unauthenticated clinical API endpoint.
"""

from __future__ import annotations

import hmac
from fastapi import Header, HTTPException, status

from backend.core.config import settings


def verify_local_api_token(
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
    authorization: str | None = Header(default=None, alias="Authorization"),
) -> str:
    """Verify the local API token from X-API-Key or Bearer Authorization header."""
    expected = settings.api_auth_token
    if not expected:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="API_AUTH_TOKEN is not configured on the server.",
        )

    token: str | None = x_api_key
    if not token and authorization and authorization.lower().startswith("bearer "):
        token = authorization[7:].strip()

    if not token or not hmac.compare_digest(token, expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid local API authentication token.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return token
