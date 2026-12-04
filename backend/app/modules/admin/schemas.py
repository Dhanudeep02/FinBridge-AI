"""Pydantic schemas for administrator APIs."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr

from app.modules.organizations.schemas import InvitableOrgRole


class AdminUserStatusUpdate(BaseModel):
    """Activate or deactivate a user account."""

    model_config = ConfigDict(extra="forbid")

    is_active: bool


class AdminMembershipAssignRequest(BaseModel):
    """Safely assign or update a user's membership in an organization."""

    model_config = ConfigDict(extra="forbid")

    user_email: EmailStr
    role: InvitableOrgRole


class AuditLogResponse(BaseModel):
    """Public audit log projection."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    actor_user_id: UUID | None
    organization_id: UUID | None
    action: str
    entity_type: str
    entity_id: UUID | None
    created_at: datetime

