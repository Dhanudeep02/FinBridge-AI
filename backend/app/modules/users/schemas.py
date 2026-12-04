"""Pydantic schemas for user profiles and preferences."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

SupportedLanguage = Literal["en", "hi", "te"]
PlatformRole = Literal["user", "admin"]


class UserResponse(BaseModel):
    """Public user profile returned by APIs (never includes password_hash)."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    full_name: str
    email: EmailStr
    phone: str | None
    preferred_language: str
    platform_role: str
    is_active: bool
    created_at: datetime


class UserProfileUpdate(BaseModel):
    """Validated payload for updating profile fields."""

    model_config = ConfigDict(extra="forbid")

    full_name: str = Field(min_length=2, max_length=120)
    phone: str | None = Field(default=None, max_length=20)

    @field_validator("full_name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Full name must contain at least 2 characters.")
        return cleaned

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            return None
        digits = "".join(ch for ch in cleaned if ch.isdigit())
        if len(digits) < 7 or len(digits) > 15:
            raise ValueError("Phone number must contain between 7 and 15 digits.")
        return cleaned


class LanguageUpdate(BaseModel):
    """Validated payload for updating interface language."""

    model_config = ConfigDict(extra="forbid")

    preferred_language: SupportedLanguage

