"""Google Identity Services (OIDC) ID token verification via Google tokeninfo over HTTPS."""

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from fastapi import HTTPException, status
import httpx

GOOGLE_TOKENINFO_URL = "https://oauth2.googleapis.com/tokeninfo"
GOOGLE_ISSUERS = ("accounts.google.com", "https://accounts.google.com")


@dataclass(frozen=True)
class GoogleUserClaims:
    """Verified identity claims extracted from a Google ID token."""

    subject: str
    email: str
    full_name: str


def _fetch_google_tokeninfo(id_token: str) -> dict[str, Any]:
    """Query Google's OAuth2 tokeninfo endpoint over TLS to validate the signed ID token."""
    try:
        response = httpx.get(
            GOOGLE_TOKENINFO_URL,
            params={"id_token": id_token},
            timeout=8.0,
        )
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to reach Google authentication service.",
        ) from exc

    if response.status_code != status.HTTP_200_OK:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired Google sign-in token.",
        )
    return dict(response.json())


def verify_google_id_token(id_token: str, *, client_id: str) -> GoogleUserClaims:
    """Verify a Google OIDC ID token's audience, issuer, expiry, and verified email."""
    if not client_id or not client_id.strip():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google sign-in is not configured on the server.",
        )

    claims = _fetch_google_tokeninfo(id_token)

    if str(claims.get("aud", "")).strip() != client_id.strip():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Google token audience mismatch.",
        )
    if claims.get("iss") not in GOOGLE_ISSUERS:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Google token issuer.",
        )

    exp_raw = claims.get("exp")
    try:
        exp_ts = int(exp_raw)
    except (TypeError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Google token missing valid expiration.",
        ) from exc
    if exp_ts <= int(datetime.now(timezone.utc).timestamp()):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Google sign-in token has expired.",
        )

    if claims.get("email_verified") not in (True, "true", "True"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Google account email is not verified.",
        )

    email = str(claims.get("email", "")).strip().lower()
    if "@" not in email:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Google token did not provide a valid email address.",
        )

    subject = str(claims.get("sub", "")).strip()
    if not subject:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Google token missing account subject.",
        )

    raw_name = str(claims.get("name") or email.split("@", 1)[0]).strip()
    full_name = raw_name[:120] if len(raw_name) >= 2 else f"{raw_name} User"

    return GoogleUserClaims(
        subject=subject,
        email=email,
        full_name=full_name,
    )
