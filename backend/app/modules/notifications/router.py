"""Notifications REST API endpoints (/api/v1/notifications)."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.modules.auth.dependencies import get_current_user
from app.modules.auth.scope import resolve_finance_scope
from app.modules.notifications.models import Notification
from app.modules.notifications.schemas import NotificationResponse
from app.modules.users.models import User

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("", response_model=list[NotificationResponse])
def list_notifications(
    organization_id: UUID | None = Query(default=None),
    unread_only: bool = Query(default=False),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[NotificationResponse]:
    """List personal or organization notifications."""
    scope_org_id = resolve_finance_scope(
        db,
        current_user=current_user,
        organization_id=organization_id,
        required_org_permission="org:read",
    )

    query = db.query(Notification)
    if scope_org_id is None:
        query = query.filter(
            Notification.user_id == current_user.id,
            Notification.organization_id.is_(None),
        )
    else:
        query = query.filter(Notification.organization_id == scope_org_id)

    if unread_only:
        query = query.filter(Notification.is_read.is_(False))

    rows = query.order_by(Notification.created_at.desc()).limit(100).all()
    return [NotificationResponse.model_validate(r) for r in rows]


@router.patch("/{notification_id}/read", response_model=NotificationResponse)
def mark_read(
    notification_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> NotificationResponse:
    """Mark a single notification as read."""
    notif = db.get(Notification, notification_id)
    if notif is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found.")

    if notif.organization_id is None:
        if notif.user_id != current_user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")
    else:
        resolve_finance_scope(
            db,
            current_user=current_user,
            organization_id=notif.organization_id,
            required_org_permission="org:read",
        )

    notif.is_read = True
    db.add(notif)
    db.commit()
    db.refresh(notif)
    return NotificationResponse.model_validate(notif)


@router.post("/read-all", status_code=status.HTTP_204_NO_CONTENT)
def mark_all_read(
    organization_id: UUID | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    """Mark all visible notifications as read."""
    scope_org_id = resolve_finance_scope(
        db,
        current_user=current_user,
        organization_id=organization_id,
        required_org_permission="org:read",
    )
    query = db.query(Notification).filter(Notification.is_read.is_(False))
    if scope_org_id is None:
        query = query.filter(
            Notification.user_id == current_user.id,
            Notification.organization_id.is_(None),
        )
    else:
        query = query.filter(Notification.organization_id == scope_org_id)

    query.update({Notification.is_read: True})
    db.commit()

