"""Authentication API endpoints (/api/v1/auth)."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.modules.auth.dependencies import get_current_user
from app.modules.auth.schemas import (
    AuthTokenResponse,
    CurrentUserResponse,
    GoogleAuthRequest,
    LoginRequest,
    LogoutRequest,
    MembershipSummary,
    RefreshRequest,
    RegisterRequest,
)
from app.modules.auth.service import (
    authenticate_with_google,
    login_user,
    logout_user,
    refresh_user_session,
    register_user,
)
from app.modules.organizations.models import Organization, OrganizationMembership
from app.modules.organizations.permissions import get_effective_permissions
from app.modules.users.models import User
from app.modules.users.schemas import UserResponse

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/register",
    response_model=AuthTokenResponse,
    status_code=status.HTTP_201_CREATED,
)
def register(payload: RegisterRequest, db: Session = Depends(get_db)) -> AuthTokenResponse:
    """Register a new user account."""
    return register_user(db, payload)


@router.post("/login", response_model=AuthTokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> AuthTokenResponse:
    """Authenticate email and password and return access + refresh tokens."""
    return login_user(db, payload)


@router.post("/google", response_model=AuthTokenResponse)
def google_login(
    payload: GoogleAuthRequest,
    db: Session = Depends(get_db),
) -> AuthTokenResponse:
    """Verify Google OIDC ID token and sign in or create the matching FinBridge account."""
    return authenticate_with_google(db, payload)


@router.post("/refresh", response_model=AuthTokenResponse)
def refresh(payload: RefreshRequest, db: Session = Depends(get_db)) -> AuthTokenResponse:
    """Rotate refresh token and issue a fresh access token."""
    return refresh_user_session(db, payload.refresh_token)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    payload: LogoutRequest | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    """Revoke current refresh token session."""
    raw_token = payload.refresh_token if payload else None
    logout_user(db, user=current_user, raw_refresh_token=raw_token)


@router.get("/me", response_model=CurrentUserResponse)
def me(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> CurrentUserResponse:
    """Return current user profile and active organization memberships."""
    rows = (
        db.query(OrganizationMembership, Organization)
        .join(Organization, Organization.id == OrganizationMembership.organization_id)
        .filter(
            OrganizationMembership.user_id == current_user.id,
            OrganizationMembership.is_active.is_(True),
            Organization.is_active.is_(True),
        )
        .all()
    )
    memberships = [
        MembershipSummary(
            organization_id=org.id,
            organization_name=org.name,
            role=membership.role,
            permissions=get_effective_permissions(membership.role, membership.permissions),
        )
        for membership, org in rows
    ]
    return CurrentUserResponse(
        user=UserResponse.model_validate(current_user),
        memberships=memberships,
    )

