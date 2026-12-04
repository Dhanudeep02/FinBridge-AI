"""Organization, membership, and staff invitation endpoints (/api/v1/organizations)."""

from datetime import datetime, timedelta, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import generate_opaque_token, hash_token
from app.database.session import get_db
from app.modules.auth.dependencies import (
    OrgContext,
    get_current_user,
    require_org_permission,
)
from app.modules.auth.service import record_audit_log
from app.modules.organizations.models import (
    BusinessInvitation,
    Organization,
    OrganizationMembership,
)
from app.modules.organizations.permissions import get_effective_permissions
from app.modules.organizations.schemas import (
    InvitationAcceptRequest,
    InvitationCreate,
    InvitationResponse,
    MembershipResponse,
    MembershipRoleUpdate,
    OrganizationCreate,
    OrganizationResponse,
    OrganizationUpdate,
)
from app.modules.users.models import User

router = APIRouter(prefix="/organizations", tags=["organizations"])


def _to_org_response(org: Organization, membership: OrganizationMembership) -> OrganizationResponse:
    return OrganizationResponse(
        id=org.id,
        name=org.name,
        owner_id=org.owner_id,
        business_type=org.business_type,
        currency=org.currency,
        is_active=org.is_active,
        created_at=org.created_at,
        caller_role=membership.role,
        caller_permissions=get_effective_permissions(membership.role, membership.permissions),
    )


@router.post("", response_model=OrganizationResponse, status_code=status.HTTP_201_CREATED)
def create_organization(
    payload: OrganizationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> OrganizationResponse:
    """Create a business organization and assign the creator as its owner."""
    org = Organization(
        name=payload.name,
        owner_id=current_user.id,
        business_type=payload.business_type,
        currency=payload.currency,
        is_active=True,
    )
    db.add(org)
    db.flush()

    membership = OrganizationMembership(
        user_id=current_user.id,
        organization_id=org.id,
        role="owner",
        permissions={},
        is_active=True,
    )
    db.add(membership)
    record_audit_log(
        db,
        action="org.create",
        entity_type="organization",
        actor_user_id=current_user.id,
        organization_id=org.id,
        entity_id=org.id,
    )
    db.commit()
    db.refresh(org)
    db.refresh(membership)
    return _to_org_response(org, membership)


@router.get("", response_model=list[OrganizationResponse])
def list_my_organizations(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[OrganizationResponse]:
    """List only organizations the authenticated user actively belongs to."""
    rows = (
        db.query(Organization, OrganizationMembership)
        .join(OrganizationMembership, OrganizationMembership.organization_id == Organization.id)
        .filter(
            OrganizationMembership.user_id == current_user.id,
            OrganizationMembership.is_active.is_(True),
            Organization.is_active.is_(True),
        )
        .order_by(Organization.created_at.desc())
        .all()
    )
    return [_to_org_response(org, membership) for org, membership in rows]


@router.get("/invitations/mine", response_model=list[InvitationResponse])
def list_my_pending_invitations(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[InvitationResponse]:
    """List pending staff/manager invitations addressed to the current user's email."""
    now = datetime.now(timezone.utc)
    rows = (
        db.query(BusinessInvitation, Organization)
        .join(Organization, Organization.id == BusinessInvitation.organization_id)
        .filter(
            BusinessInvitation.invited_email == current_user.email.lower(),
            BusinessInvitation.status == "pending",
            Organization.is_active.is_(True),
        )
        .order_by(BusinessInvitation.created_at.desc())
        .all()
    )
    results: list[InvitationResponse] = []
    for inv, org in rows:
        exp = inv.expires_at if inv.expires_at.tzinfo else inv.expires_at.replace(tzinfo=timezone.utc)
        if exp <= now:
            continue
        results.append(
            InvitationResponse(
                id=inv.id,
                organization_id=inv.organization_id,
                organization_name=org.name,
                invited_email=inv.invited_email,
                role=inv.role,
                status=inv.status,
                expires_at=inv.expires_at,
                created_at=inv.created_at,
            )
        )
    return results


@router.post("/invitations/accept", response_model=OrganizationResponse)
def accept_invitation(
    payload: InvitationAcceptRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> OrganizationResponse:
    """Accept an organization invitation matching the authenticated user's email."""
    if not payload.invite_token and not payload.invitation_id:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Provide either invite_token or invitation_id.",
        )

    query = db.query(BusinessInvitation)
    if payload.invite_token:
        query = query.filter(BusinessInvitation.token_hash == hash_token(payload.invite_token))
    else:
        query = query.filter(BusinessInvitation.id == payload.invitation_id)

    invitation = query.first()
    if invitation is None or invitation.status != "pending":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Pending invitation not found.",
        )

    if invitation.invited_email.lower() != current_user.email.lower():
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This invitation belongs to a different email address.",
        )

    now = datetime.now(timezone.utc)
    expires_at = (
        invitation.expires_at
        if invitation.expires_at.tzinfo
        else invitation.expires_at.replace(tzinfo=timezone.utc)
    )
    if expires_at <= now:
        invitation.status = "expired"
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invitation has expired.",
        )

    org = db.get(Organization, invitation.organization_id)
    if org is None or not org.is_active:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found.")

    membership = (
        db.query(OrganizationMembership)
        .filter(
            OrganizationMembership.organization_id == org.id,
            OrganizationMembership.user_id == current_user.id,
        )
        .first()
    )
    if membership is None:
        membership = OrganizationMembership(
            user_id=current_user.id,
            organization_id=org.id,
            role=invitation.role,
            permissions={},
            is_active=True,
        )
        db.add(membership)
    else:
        membership.role = invitation.role
        membership.is_active = True
        db.add(membership)

    invitation.status = "accepted"
    db.add(invitation)
    record_audit_log(
        db,
        action="org.invite_accept",
        entity_type="organization_membership",
        actor_user_id=current_user.id,
        organization_id=org.id,
        entity_id=invitation.id,
    )
    db.commit()
    db.refresh(membership)
    return _to_org_response(org, membership)


@router.get("/{org_id}", response_model=OrganizationResponse)
def get_organization(
    context: OrgContext = Depends(require_org_permission("org:read")),
) -> OrganizationResponse:
    """Fetch details for an organization the user belongs to."""
    return _to_org_response(context.organization, context.membership)


@router.put("/{org_id}", response_model=OrganizationResponse)
def update_organization(
    payload: OrganizationUpdate,
    db: Session = Depends(get_db),
    context: OrgContext = Depends(require_org_permission("org:update")),
) -> OrganizationResponse:
    """Update organization profile (owner only)."""
    org = context.organization
    org.name = payload.name
    org.business_type = payload.business_type
    db.add(org)
    record_audit_log(
        db,
        action="org.update",
        entity_type="organization",
        actor_user_id=context.user.id,
        organization_id=org.id,
        entity_id=org.id,
    )
    db.commit()
    db.refresh(org)
    return _to_org_response(org, context.membership)


@router.get("/{org_id}/members", response_model=list[MembershipResponse])
def list_organization_members(
    db: Session = Depends(get_db),
    context: OrgContext = Depends(require_org_permission("members:read")),
) -> list[MembershipResponse]:
    """List active members of an organization (owner and manager)."""
    rows = (
        db.query(OrganizationMembership, User)
        .join(User, User.id == OrganizationMembership.user_id)
        .filter(
            OrganizationMembership.organization_id == context.organization.id,
            OrganizationMembership.is_active.is_(True),
        )
        .order_by(OrganizationMembership.created_at.asc())
        .all()
    )
    return [
        MembershipResponse(
            id=membership.id,
            user_id=membership.user_id,
            organization_id=membership.organization_id,
            full_name=user.full_name,
            email=user.email,
            role=membership.role,
            permissions=get_effective_permissions(membership.role, membership.permissions),
            is_active=membership.is_active,
            created_at=membership.created_at,
        )
        for membership, user in rows
    ]


@router.post(
    "/{org_id}/invitations",
    response_model=InvitationResponse,
    status_code=status.HTTP_201_CREATED,
)
def invite_staff_member(
    payload: InvitationCreate,
    db: Session = Depends(get_db),
    context: OrgContext = Depends(require_org_permission("members:invite")),
) -> InvitationResponse:
    """Invite a manager or staff member to the organization (owner only)."""
    existing_member = (
        db.query(OrganizationMembership)
        .join(User, User.id == OrganizationMembership.user_id)
        .filter(
            OrganizationMembership.organization_id == context.organization.id,
            OrganizationMembership.is_active.is_(True),
            User.email == payload.email,
        )
        .first()
    )
    if existing_member is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User is already an active member of this organization.",
        )

    existing_pending = (
        db.query(BusinessInvitation)
        .filter(
            BusinessInvitation.organization_id == context.organization.id,
            BusinessInvitation.invited_email == payload.email,
            BusinessInvitation.status == "pending",
        )
        .first()
    )
    if existing_pending is not None:
        existing_pending.status = "revoked"
        db.add(existing_pending)

    raw_token = generate_opaque_token()
    expires_at = datetime.now(timezone.utc) + timedelta(
        hours=get_settings().invite_token_expire_hours
    )
    invitation = BusinessInvitation(
        organization_id=context.organization.id,
        invited_email=payload.email,
        role=payload.role,
        invited_by_user_id=context.user.id,
        token_hash=hash_token(raw_token),
        status="pending",
        expires_at=expires_at,
    )
    db.add(invitation)
    db.flush()
    record_audit_log(
        db,
        action="org.invite",
        entity_type="business_invitation",
        actor_user_id=context.user.id,
        organization_id=context.organization.id,
        entity_id=invitation.id,
    )
    db.commit()
    db.refresh(invitation)
    return InvitationResponse(
        id=invitation.id,
        organization_id=invitation.organization_id,
        organization_name=context.organization.name,
        invited_email=invitation.invited_email,
        role=invitation.role,
        status=invitation.status,
        expires_at=invitation.expires_at,
        created_at=invitation.created_at,
        invite_token=raw_token,
    )


@router.get("/{org_id}/invitations", response_model=list[InvitationResponse])
def list_organization_invitations(
    db: Session = Depends(get_db),
    context: OrgContext = Depends(require_org_permission("members:invite")),
) -> list[InvitationResponse]:
    """List invitations created for this organization (owner only)."""
    invitations = (
        db.query(BusinessInvitation)
        .filter(BusinessInvitation.organization_id == context.organization.id)
        .order_by(BusinessInvitation.created_at.desc())
        .all()
    )
    return [
        InvitationResponse(
            id=inv.id,
            organization_id=inv.organization_id,
            organization_name=context.organization.name,
            invited_email=inv.invited_email,
            role=inv.role,
            status=inv.status,
            expires_at=inv.expires_at,
            created_at=inv.created_at,
        )
        for inv in invitations
    ]


@router.delete("/{org_id}/invitations/{invitation_id}", status_code=status.HTTP_204_NO_CONTENT)
def revoke_invitation(
    invitation_id: UUID,
    db: Session = Depends(get_db),
    context: OrgContext = Depends(require_org_permission("members:invite")),
) -> None:
    """Revoke a pending invitation (owner only)."""
    invitation = (
        db.query(BusinessInvitation)
        .filter(
            BusinessInvitation.id == invitation_id,
            BusinessInvitation.organization_id == context.organization.id,
        )
        .first()
    )
    if invitation is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invitation not found.")
    invitation.status = "revoked"
    db.add(invitation)
    record_audit_log(
        db,
        action="org.invite_revoke",
        entity_type="business_invitation",
        actor_user_id=context.user.id,
        organization_id=context.organization.id,
        entity_id=invitation.id,
    )
    db.commit()


@router.put("/{org_id}/members/{member_id}", response_model=MembershipResponse)
def update_member_role(
    member_id: UUID,
    payload: MembershipRoleUpdate,
    db: Session = Depends(get_db),
    context: OrgContext = Depends(require_org_permission("members:update")),
) -> MembershipResponse:
    """Update a staff/manager member's role (owner only)."""
    membership = (
        db.query(OrganizationMembership)
        .filter(
            OrganizationMembership.id == member_id,
            OrganizationMembership.organization_id == context.organization.id,
            OrganizationMembership.is_active.is_(True),
        )
        .first()
    )
    if membership is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Member not found.")
    if membership.role == "owner":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot demote the organization owner.",
        )

    membership.role = payload.role
    db.add(membership)
    record_audit_log(
        db,
        action="org.member_role_update",
        entity_type="organization_membership",
        actor_user_id=context.user.id,
        organization_id=context.organization.id,
        entity_id=membership.id,
    )
    db.commit()
    db.refresh(membership)
    member_user = db.get(User, membership.user_id)
    assert member_user is not None
    return MembershipResponse(
        id=membership.id,
        user_id=membership.user_id,
        organization_id=membership.organization_id,
        full_name=member_user.full_name,
        email=member_user.email,
        role=membership.role,
        permissions=get_effective_permissions(membership.role, membership.permissions),
        is_active=membership.is_active,
        created_at=membership.created_at,
    )


@router.delete("/{org_id}/members/{member_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_member(
    member_id: UUID,
    db: Session = Depends(get_db),
    context: OrgContext = Depends(require_org_permission("members:remove")),
) -> None:
    """Deactivate a staff/manager membership (owner only)."""
    membership = (
        db.query(OrganizationMembership)
        .filter(
            OrganizationMembership.id == member_id,
            OrganizationMembership.organization_id == context.organization.id,
            OrganizationMembership.is_active.is_(True),
        )
        .first()
    )
    if membership is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Member not found.")
    if membership.role == "owner":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot remove the organization owner.",
        )

    membership.is_active = False
    db.add(membership)
    record_audit_log(
        db,
        action="org.member_remove",
        entity_type="organization_membership",
        actor_user_id=context.user.id,
        organization_id=context.organization.id,
        entity_id=membership.id,
    )
    db.commit()


@router.get("/{org_id}/management-summary")
def management_summary(
    context: OrgContext = Depends(require_org_permission("operations:manage")),
) -> dict[str, str]:
    """Manager/owner-scoped operational endpoint verifying manager vs staff permissions."""
    return {
        "organization_id": str(context.organization.id),
        "organization_name": context.organization.name,
        "caller_role": context.membership.role,
        "scope": "operations:manage",
    }


@router.get("/{org_id}/staff-workspace")
def staff_workspace(
    context: OrgContext = Depends(require_org_permission("operations:record")),
) -> dict[str, str]:
    """Staff/manager/owner-scoped operational endpoint verifying org isolation."""
    return {
        "organization_id": str(context.organization.id),
        "organization_name": context.organization.name,
        "caller_role": context.membership.role,
        "scope": "operations:record",
    }

