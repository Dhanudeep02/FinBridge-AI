"""Event ingestion and inbox history endpoints (/api/v1/events)."""

from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.events.schemas import EventEnvelope, FinancialEventResponse
from app.events.service import ingest_event, list_event_history, retry_event
from app.modules.auth.dependencies import get_current_user
from app.modules.users.models import User
from app.realtime.manager import realtime_manager

router = APIRouter(prefix="/events", tags=["events"])


@router.post("/ingest", response_model=FinancialEventResponse, status_code=status.HTTP_201_CREATED)
async def ingest(
    envelope: EventEnvelope,
    response: Response,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> FinancialEventResponse:
    """Validate, deduplicate, persist, and process a normalized financial event."""
    result, ws_payload = ingest_event(db, envelope=envelope, actor_user=current_user)
    if result.duplicate:
        response.status_code = status.HTTP_200_OK
    elif result.status == "failed":
        response.status_code = status.HTTP_202_ACCEPTED

    if ws_payload is not None:
        await realtime_manager.broadcast_event(
            user_id=result.user_id,
            organization_id=result.organization_id,
            payload=ws_payload,
        )
    return result


@router.get("/history", response_model=list[FinancialEventResponse])
def history(
    organization_id: UUID | None = Query(default=None),
    source: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[FinancialEventResponse]:
    """List authorized event inbox records."""
    return list_event_history(
        db,
        current_user=current_user,
        organization_id=organization_id,
        source=source,
        status_filter=status_filter,
    )


@router.post("/{event_id}/retry", response_model=FinancialEventResponse)
async def retry(
    event_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> FinancialEventResponse:
    """Retry processing a failed inbox event safely."""
    result, ws_payload = retry_event(db, event_row_id=event_id, current_user=current_user)
    if ws_payload is not None:
        await realtime_manager.broadcast_event(
            user_id=result.user_id,
            organization_id=result.organization_id,
            payload=ws_payload,
        )
    return result

