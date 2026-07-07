"""Validates inbound OAuth2/OIDC bearer tokens issued by PingFederate.

Callers (Streamlit UI, other services, scripts) obtain an access token from
PingFederate themselves and send it as `Authorization: Bearer <token>`. This
module only verifies that token - it does not acquire one. Verification
fetches PingFederate's public signing keys from its JWKS endpoint (cached),
checks the signature, expiry, issuer, and audience, and optionally a
required scope.
"""

import logging

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.backend.core.config import settings

logger = logging.getLogger(__name__)

_bearer_scheme = HTTPBearer(auto_error=False)

# Constructing PyJWKClient does not make a network call; keys are fetched
# (and cached for pingfed_jwks_cache_seconds) on first use.
_jwks_client = jwt.PyJWKClient(
    settings.pingfed_jwks_url,
    cache_keys=True,
    lifespan=settings.pingfed_jwks_cache_seconds,
)


def verify_token(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
) -> dict:
    """FastAPI dependency: returns the validated token claims, or raises 401/403."""
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing bearer token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = credentials.credentials
    try:
        signing_key = _jwks_client.get_signing_key_from_jwt(token)
        claims = jwt.decode(
            token,
            signing_key.key,
            algorithms=["RS256"],
            audience=settings.pingfed_audience,
            issuer=settings.pingfed_issuer,
        )
    except jwt.PyJWTError as exc:
        logger.warning("Bearer token rejected: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid token: {exc}",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    if settings.pingfed_required_scope:
        granted_scopes = claims.get("scope", "").split()
        if settings.pingfed_required_scope not in granted_scopes:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Token missing required scope '{settings.pingfed_required_scope}'",
            )

    return claims
