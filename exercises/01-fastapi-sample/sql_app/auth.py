"""Authentication utilities for API token handling."""
from __future__ import annotations

import hashlib
import hmac
import logging
import os
import secrets

LOGGER = logging.getLogger("sql_app.auth")

HEADER_NAME = "X-API-TOKEN"

_APP_TOKEN_SECRET_ENV = "APP_TOKEN_SECRET"
_DEFAULT_SECRET = "dev-secret"


def _secret_bytes() -> bytes:
    secret = os.getenv(_APP_TOKEN_SECRET_ENV, _DEFAULT_SECRET)
    return secret.encode("utf-8")


def generate_token() -> str:
    """Generate a random API token to return to the caller."""
    token = secrets.token_urlsafe(32)
    LOGGER.debug("Generated API token", extra={"event": "auth.token_generated"})
    return token


def token_hash(token: str) -> str:
    """Return the HMAC-SHA256 digest for the given token using the app secret."""
    digest = hmac.new(_secret_bytes(), token.encode("utf-8"), hashlib.sha256).hexdigest()
    return digest


def masked(token: str) -> str:
    """Mask a token for logging purposes."""
    if len(token) <= 4:
        return "***"
    return f"***{token[-4:]}"
