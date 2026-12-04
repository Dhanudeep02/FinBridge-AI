"""Pydantic schemas for Notifications."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class NotificationResponse(BaseModel):
    """In-app notification entry."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    organization_id: UUID | None
    title: str
    message: str
    notification_type: str
    is_read: bool
    created_at: datetime

