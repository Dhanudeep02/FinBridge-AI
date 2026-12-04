"""Administrator API endpoints (/api/v1/admin)."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.modules.admin.schemas import (
    AdminMembershipAssignRequest,
    AdminUserStatusUpdate,
    AuditLogResponse,
)
from app.modules.auth.dependencies import require_platform_admin
from app.modules.auth.models import AuditLog
from app.modules.auth.service import record_audit_log
from app.modules.organizations.models import Organization, OrganizationMembership
from app.modules.organizations.permissions import get_effective_permissions
from app.modules.organizations.schemas import MembershipResponse
from app.modules.users.models import User
from app.modules.users.schemas import UserResponse

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/users", response_model=list[UserResponse])
def list_users(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_platform_admin),
) -> list[User]:
    """List application users (admin only)."""
    return db.query(User).order_by(User.created_at.desc()).all()


@router.patch("/users/{user_id}/status", response_model=UserResponse)
def update_user_status(
    user_id: UUID,
    payload: AdminUserStatusUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_platform_admin),
) -> User:
    """Activate or deactivate a user account (admin only; cannot self-deactivate)."""
    if user_id == admin.id and not payload.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Administrators cannot deactivate their own account.",
        )

    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    user.is_active = payload.is_active
    db.add(user)
    record_audit_log(
        db,
        action="admin.user_status_update",
        entity_type="user",
        actor_user_id=admin.id,
        entity_id=user.id,
    )
    db.commit()
    db.refresh(user)
    return user


@router.post("/organizations/{org_id}/members", response_model=MembershipResponse)
def admin_assign_org_membership(
    org_id: UUID,
    payload: AdminMembershipAssignRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(require_platform_admin),
) -> MembershipResponse:
    """Administrator-managed membership assignment for an organization."""
    org = db.get(Organization, org_id)
    if org is None or not org.is_active:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found.")

    target_user = (
        db.query(User)
        .filter(User.email == str(payload.user_email).strip().lower())
        .first()
    )
    if target_user is None or not target_user.is_active:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Active user not found.")

    membership = (
        db.query(OrganizationMembership)
        .filter(
            OrganizationMembership.organization_id == org.id,
            OrganizationMembership.user_id == target_user.id,
        )
        .first()
    )
    if membership is not None and membership.role == "owner":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot reassign the organization owner's role via staff assignment.",
        )

    if membership is None:
        membership = OrganizationMembership(
            user_id=target_user.id,
            organization_id=org.id,
            role=payload.role,
            permissions={},
            is_active=True,
        )
    else:
        membership.role = payload.role
        membership.is_active = True

    db.add(membership)
    db.flush()
    record_audit_log(
        db,
        action="admin.org_member_assign",
        entity_type="organization_membership",
        actor_user_id=admin.id,
        organization_id=org.id,
        entity_id=membership.id,
    )
    db.commit()
    db.refresh(membership)
    return MembershipResponse(
        id=membership.id,
        user_id=membership.user_id,
        organization_id=membership.organization_id,
        full_name=target_user.full_name,
        email=target_user.email,
        role=membership.role,
        permissions=get_effective_permissions(membership.role, membership.permissions),
        is_active=membership.is_active,
        created_at=membership.created_at,
    )


@router.get("/audit-logs", response_model=list[AuditLogResponse])
def list_audit_logs(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_platform_admin),
) -> list[AuditLog]:
    """List recent security and administrative audit logs (admin only)."""
    return db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(100).all()

