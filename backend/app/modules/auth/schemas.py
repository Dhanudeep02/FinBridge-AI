"""Pydantic schemas for authentication and session lifecycle."""

from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.modules.users.schemas import SupportedLanguage, UserResponse


class RegisterRequest(BaseModel):
    """User registration request (platform_role is never accepted from client)."""

    model_config = ConfigDict(extra="forbid")

    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    phone: str | None = Field(default=None, max_length=20)
    preferred_language: SupportedLanguage = "en"

    @field_validator("full_name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Full name must contain at least 2 characters.")
        return cleaned

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()

    @field_validator("password")
    @classmethod
    def check_password_strength(cls, value: str) -> str:
        if not any(ch.isalpha() for ch in value) or not any(ch.isdigit() for ch in value):
            raise ValueError("Password must include at least one letter and one number.")
        return value


class LoginRequest(BaseModel):
    """User login request."""

    model_config = ConfigDict(extra="forbid")

    email: EmailStr
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()


class GoogleAuthRequest(BaseModel):
    """Google Identity Services ID token exchange request."""

    model_config = ConfigDict(extra="forbid")

    id_token: str = Field(min_length=20, max_length=8192)
    preferred_language: SupportedLanguage = "en"


class RefreshRequest(BaseModel):
    """Refresh token rotation request."""

    model_config = ConfigDict(extra="forbid")

    refresh_token: str = Field(min_length=16, max_length=512)


class LogoutRequest(BaseModel):
    """Logout request revoking the provided refresh token family."""

    model_config = ConfigDict(extra="forbid")

    refresh_token: str | None = Field(default=None, min_length=16, max_length=512)


class MembershipSummary(BaseModel):
    """Caller's membership and effective permissions for a single organization."""

    organization_id: UUID
    organization_name: str
    role: str
    permissions: list[str]


class AuthTokenResponse(BaseModel):
    """Issued authentication tokens and authenticated user profile."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserResponse


class CurrentUserResponse(BaseModel):
    """Current user profile with active organization memberships."""

    user: UserResponse
    memberships: list[MembershipSummary]

