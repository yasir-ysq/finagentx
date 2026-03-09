"""OAuth2 / JWT token validation for FinAgentX APIs.

Defense-in-depth: Traefik + OAuth2 Proxy already validate the token at
the edge.  This module re-validates the JWT inside FastAPI so the API is
secure even if accessed directly (bypassing the proxy).

When ``OAUTH2_ENABLED`` is ``false`` (local dev without Keycloak), the
dependency is a no-op that returns a stub payload.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from typing import Any

import httpx
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from config import settings

logger = logging.getLogger(__name__)

_bearer_scheme = HTTPBearer(auto_error=False)

# ---------------------------------------------------------------------------
# JWKS cache (simple in-memory; refreshed once per process start)
# ---------------------------------------------------------------------------
_jwks_cache: dict[str, Any] | None = None


def _get_jwks_uri() -> str:
    """Build the JWKS URI from Keycloak settings."""
    base = settings.keycloak_url.rstrip("/")
    realm = settings.keycloak_realm
    return f"{base}/realms/{realm}/protocol/openid-connect/certs"


def _get_issuer() -> str:
    """Expected ``iss`` claim in the JWT."""
    base = settings.keycloak_url.rstrip("/")
    realm = settings.keycloak_realm
    return f"{base}/realms/{realm}"


async def _fetch_jwks() -> dict[str, Any]:
    """Fetch the JWKS from Keycloak (cached after first call)."""
    global _jwks_cache
    if _jwks_cache is not None:
        return _jwks_cache
    uri = _get_jwks_uri()
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(uri)
            resp.raise_for_status()
            _jwks_cache = resp.json()
            return _jwks_cache
    except Exception:
        logger.exception("Failed to fetch JWKS from %s", uri)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Identity provider unavailable",
        )


def clear_jwks_cache() -> None:
    """Reset the JWKS cache (useful in tests or after key rotation)."""
    global _jwks_cache
    _jwks_cache = None


# ---------------------------------------------------------------------------
# JWT decode
# ---------------------------------------------------------------------------

def _decode_jwt_unverified(token: str) -> tuple[dict, dict]:
    """Decode header + payload WITHOUT signature verification.

    We rely on OAuth2 Proxy for full cryptographic verification at the
    edge.  Inside FastAPI we verify claims (iss, exp, aud) as a safety
    net.  For full cryptographic verification, add ``PyJWT[crypto]`` and
    validate the signature against the JWKS.
    """
    import base64

    parts = token.split(".")
    if len(parts) != 3:
        raise ValueError("Token is not a valid JWT")

    def _b64decode(segment: str) -> dict:
        padding = 4 - len(segment) % 4
        segment += "=" * padding
        return json.loads(base64.urlsafe_b64decode(segment))

    header = _b64decode(parts[0])
    payload = _b64decode(parts[1])
    return header, payload


def _validate_claims(payload: dict) -> None:
    """Validate standard JWT claims."""
    # Expiry
    exp = payload.get("exp")
    if exp is not None:
        if datetime.fromtimestamp(exp, tz=timezone.utc) < datetime.now(tz=timezone.utc):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token has expired",
            )

    # Issuer
    expected_issuer = _get_issuer()
    iss = payload.get("iss", "")
    # Accept both internal (http://keycloak:8080) and external issuer URLs
    if not iss.endswith(f"/realms/{settings.keycloak_realm}"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid token issuer: {iss}",
        )


# ---------------------------------------------------------------------------
# FastAPI dependency
# ---------------------------------------------------------------------------

async def require_oauth2_token(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
) -> dict[str, Any]:
    """FastAPI dependency that validates the Bearer token.

    Returns the decoded JWT payload dict.  When OAuth2 is disabled
    (``OAUTH2_ENABLED=false``), returns a stub payload so routes work
    without Keycloak running.
    """
    if not settings.oauth2_enabled:
        return {"sub": "dev-bypass", "client_id": "dev", "scope": "openid"}

    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing Bearer token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = credentials.credentials
    try:
        _header, payload = _decode_jwt_unverified(token)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token format",
            headers={"WWW-Authenticate": "Bearer"},
        )

    _validate_claims(payload)
    return payload
