"""Password hashing (Argon2id), JWT tokens, and cryptographic helpers."""

from datetime import datetime, timedelta, timezone
import hashlib
import secrets
from typing import Any
from uuid import UUID, uuid4

import jwt
from pwdlib import PasswordHash

from app.core.config import get_settings

_password_hasher = PasswordHash.recommended()


class TokenError(Exception):
    """Raised when an access token is invalid, expired, or misconfigured."""


def _require_jwt_secret() -> str:
    secret = get_settings().jwt_secret_key
    if not secret or len(secret.strip()) < 16:
        raise RuntimeError(
            "JWT_SECRET_KEY is not configured (must be at least 16 characters)."
        )
    return secret


def hash_password(plain_password: str) -> str:
    """Hash a plaintext password using Argon2id."""
    return _password_hasher.hash(plain_password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verify a plaintext password against a stored Argon2id hash."""
    if not plain_password or not password_hash:
        return False
    return _password_hasher.verify(plain_password, password_hash)


def create_access_token(user_id: UUID, platform_role: str) -> str:
    """Create a short-lived signed JWT access token."""
    settings = get_settings()
    secret = _require_jwt_secret()
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(minutes=settings.access_token_expire_minutes)
    payload: dict[str, Any] = {
        "sub": str(user_id),
        "role": platform_role,
        "type": "access",
        "jti": str(uuid4()),
        "iat": int(now.timestamp()),
        "exp": int(expires_at.timestamp()),
    }
    return jwt.encode(payload, secret, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict[str, Any]:
    """Decode and validate a JWT access token."""
    settings = get_settings()
    try:
        secret = _require_jwt_secret()
        payload = jwt.decode(
            token,
            secret,
            algorithms=[settings.jwt_algorithm],
            options={"require": ["sub", "exp", "jti", "type"]},
        )
    except RuntimeError:
        raise
    except jwt.PyJWTError as exc:
        raise TokenError("Invalid or expired authentication token.") from exc

    if payload.get("type") != "access":
        raise TokenError("Invalid token type.")
    return payload


def generate_opaque_token() -> str:
    """Generate a high-entropy URL-safe opaque token for refresh/invitations."""
    return secrets.token_urlsafe(48)


def hash_token(token: str) -> str:
    """Compute SHA-256 hex digest of an opaque token for safe DB storage."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()

