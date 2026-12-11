"""Authentication, token rotation, and audit logging service functions."""

from datetime import datetime, timedelta, timezone
import logging
from uuid import UUID, uuid4

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import (
    create_access_token,
    generate_opaque_token,
    hash_password,
    hash_token,
    verify_password,
)
from app.modules.auth.google_oidc import verify_google_id_token
from app.modules.auth.models import AuditLog, RefreshToken
from app.modules.auth.schemas import (
    AuthTokenResponse,
    GoogleAuthRequest,
    LoginRequest,
    RegisterRequest,
)
from app.modules.users.models import User
from app.modules.users.schemas import UserResponse

logger = logging.getLogger(__name__)


def record_audit_log(
    db: Session,
    *,
    action: str,
    entity_type: str,
    actor_user_id: UUID | None = None,
    organization_id: UUID | None = None,
    entity_id: UUID | None = None,
) -> None:
    """Append an audit log entry without recording sensitive payloads or secrets."""
    db.add(
        AuditLog(
            actor_user_id=actor_user_id,
            organization_id=organization_id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
        )
    )


def _issue_session_tokens(
    db: Session,
    user: User,
    *,
    family_id: UUID | None = None,
) -> AuthTokenResponse:
    settings = get_settings()
    raw_refresh = generate_opaque_token()
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(days=settings.refresh_token_expire_days)

    db.add(
        RefreshToken(
            user_id=user.id,
            token_hash=hash_token(raw_refresh),
            family_id=family_id or uuid4(),
            expires_at=expires_at,
        )
    )

    access_token = create_access_token(user.id, user.platform_role)
    return AuthTokenResponse(
        access_token=access_token,
        refresh_token=raw_refresh,
        expires_in=settings.access_token_expire_minutes * 60,
        user=UserResponse.model_validate(user),
    )


def register_user(db: Session, payload: RegisterRequest) -> AuthTokenResponse:
    """Create a new individual user account and issue initial tokens."""
    existing = db.query(User).filter(User.email == payload.email).first()
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(
        full_name=payload.full_name,
        email=payload.email,
        password_hash=hash_password(payload.password),
        phone=payload.phone,
        preferred_language=payload.preferred_language,
        platform_role="user",
        is_active=True,
    )
    db.add(user)
    db.flush()

    record_audit_log(
        db,
        action="auth.register",
        entity_type="user",
        actor_user_id=user.id,
        entity_id=user.id,
    )
    tokens = _issue_session_tokens(db, user)
    db.commit()
    db.refresh(user)
    logger.info("Registered user_id=%s", user.id)
    return tokens


def login_user(db: Session, payload: LoginRequest) -> AuthTokenResponse:
    """Authenticate user credentials and issue rotated tokens."""
    user = db.query(User).filter(User.email == payload.email).first()
    if user is None or not verify_password(payload.password, user.password_hash):
        record_audit_log(
            db,
            action="auth.login_failed",
            entity_type="user",
            actor_user_id=user.id if user else None,
            entity_id=user.id if user else None,
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is deactivated.",
        )

    record_audit_log(
        db,
        action="auth.login",
        entity_type="user",
        actor_user_id=user.id,
        entity_id=user.id,
    )
    tokens = _issue_session_tokens(db, user)
    db.commit()
    logger.info("Authenticated user_id=%s", user.id)
    return tokens


def authenticate_with_google(db: Session, payload: GoogleAuthRequest) -> AuthTokenResponse:
    """Authenticate or auto-register a verified Google user and issue session tokens."""
    client_id = get_settings().google_client_id
    if not client_id or not client_id.strip():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google sign-in is not configured on the server (set GOOGLE_CLIENT_ID).",
        )

    claims = verify_google_id_token(payload.id_token, client_id=client_id)
    user = db.query(User).filter(User.email == claims.email).first()

    if user is None:
        user = User(
            full_name=claims.full_name,
            email=claims.email,
            # Random high-entropy password hash prevents password login unless explicitly reset.
            password_hash=hash_password(generate_opaque_token()),
            phone=None,
            preferred_language=payload.preferred_language,
            platform_role="user",
            is_active=True,
        )
        db.add(user)
        db.flush()
        audit_action = "auth.google_register"
    else:
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User account is deactivated.",
            )
        audit_action = "auth.google_login"

    record_audit_log(
        db,
        action=audit_action,
        entity_type="user",
        actor_user_id=user.id,
        entity_id=user.id,
    )
    tokens = _issue_session_tokens(db, user)
    db.commit()
    db.refresh(user)
    logger.info("Authenticated Google user_id=%s action=%s", user.id, audit_action)
    return tokens


def refresh_user_session(db: Session, raw_refresh_token: str) -> AuthTokenResponse:
    """Rotate refresh token; revoke entire family if a revoked token is replayed."""
    token_record = (
        db.query(RefreshToken)
        .filter(RefreshToken.token_hash == hash_token(raw_refresh_token))
        .first()
    )
    if token_record is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token.",
        )

    now = datetime.now(timezone.utc)
    if token_record.revoked_at is not None:
        # Replay detected: revoke every token in this session family.
        (
            db.query(RefreshToken)
            .filter(
                RefreshToken.family_id == token_record.family_id,
                RefreshToken.revoked_at.is_(None),
            )
            .update({RefreshToken.revoked_at: now})
        )
        record_audit_log(
            db,
            action="auth.refresh_replay_detected",
            entity_type="refresh_token_family",
            actor_user_id=token_record.user_id,
            entity_id=token_record.family_id,
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token has been revoked.",
        )

    expires_at = token_record.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at <= now:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token has expired.",
        )

    user = db.get(User, token_record.user_id)
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account is inactive or unavailable.",
        )

    token_record.revoked_at = now
    db.add(token_record)
    tokens = _issue_session_tokens(db, user, family_id=token_record.family_id)
    db.commit()
    return tokens


def logout_user(
    db: Session,
    *,
    user: User,
    raw_refresh_token: str | None,
) -> None:
    """Revoke the provided refresh token family or all active tokens for the user."""
    now = datetime.now(timezone.utc)
    if raw_refresh_token:
        token_record = (
            db.query(RefreshToken)
            .filter(
                RefreshToken.token_hash == hash_token(raw_refresh_token),
                RefreshToken.user_id == user.id,
            )
            .first()
        )
        if token_record is not None:
            (
                db.query(RefreshToken)
                .filter(
                    RefreshToken.family_id == token_record.family_id,
                    RefreshToken.revoked_at.is_(None),
                )
                .update({RefreshToken.revoked_at: now})
            )
    else:
        (
            db.query(RefreshToken)
            .filter(
                RefreshToken.user_id == user.id,
                RefreshToken.revoked_at.is_(None),
            )
            .update({RefreshToken.revoked_at: now})
        )

    record_audit_log(
        db,
        action="auth.logout",
        entity_type="user",
        actor_user_id=user.id,
        entity_id=user.id,
    )
    db.commit()

