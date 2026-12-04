"""Pydantic schemas for organizations, memberships, and staff invitations."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.core.validators import validate_supported_currency

OrgRole = Literal["owner", "manager", "staff"]
InvitableOrgRole = Literal["manager", "staff"]


class OrganizationCreate(BaseModel):
    """Create a new business organization."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=2, max_length=150)
    business_type: str = Field(default="retail", min_length=2, max_length=60)
    currency: str = Field(default="INR", min_length=3, max_length=3)

    @field_validator("name", "business_type")
    @classmethod
    def strip_text(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Field must contain at least 2 characters.")
        return cleaned

    @field_validator("currency")
    @classmethod
    def normalize_currency(cls, value: str) -> str:
        return validate_supported_currency(value)


class OrganizationUpdate(BaseModel):
    """Update organization profile."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=2, max_length=150)
    business_type: str = Field(min_length=2, max_length=60)

    @field_validator("name", "business_type")
    @classmethod
    def strip_text(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Field must contain at least 2 characters.")
        return cleaned


class OrganizationResponse(BaseModel):
    """Organization summary with caller's effective role and permissions."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    owner_id: UUID
    business_type: str
    currency: str
    is_active: bool
    created_at: datetime
    caller_role: str | None = None
    caller_permissions: list[str] = Field(default_factory=list)


class MembershipResponse(BaseModel):
    """Organization member summary."""

    id: UUID
    user_id: UUID
    organization_id: UUID
    full_name: str
    email: EmailStr
    role: str
    permissions: list[str]
    is_active: bool
    created_at: datetime


class MembershipRoleUpdate(BaseModel):
    """Update a member's organization role."""

    model_config = ConfigDict(extra="forbid")

    role: InvitableOrgRole


class InvitationCreate(BaseModel):
    """Invite a business manager or staff member by email."""

    model_config = ConfigDict(extra="forbid")

    email: EmailStr
    role: InvitableOrgRole = "staff"

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()


class InvitationResponse(BaseModel):
    """Invitation metadata; invite_token is returned only at creation time to the owner."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    organization_name: str | None = None
    invited_email: EmailStr
    role: str
    status: str
    expires_at: datetime
    created_at: datetime
    invite_token: str | None = None


class InvitationAcceptRequest(BaseModel):
    """Accept a pending organization invitation by token or invitation ID."""

    model_config = ConfigDict(extra="forbid")

    invite_token: str | None = Field(default=None, min_length=16, max_length=256)
    invitation_id: UUID | None = None

