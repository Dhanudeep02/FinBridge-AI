"""Shared personal vs organization ownership scope resolver."""

from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.modules.organizations.models import Organization, OrganizationMembership
from app.modules.organizations.permissions import has_org_permission
from app.modules.users.models import User


def resolve_finance_scope(
    db: Session,
    *,
    current_user: User,
    organization_id: UUID | None,
    required_org_permission: str = "operations:record",
) -> UUID | None:
    """Validate that the caller can access either personal scope (None) or an organization."""
    if organization_id is None:
        return None

    org = db.get(Organization, organization_id)
    if org is None or not org.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found.",
        )

    membership = (
        db.query(OrganizationMembership)
        .filter(
            OrganizationMembership.organization_id == organization_id,
            OrganizationMembership.user_id == current_user.id,
            OrganizationMembership.is_active.is_(True),
        )
        .first()
    )
    if membership is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied for this organization.",
        )

    if not has_org_permission(membership.role, required_org_permission, membership.permissions):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Missing required organization permission: {required_org_permission}",
        )

    return organization_id

