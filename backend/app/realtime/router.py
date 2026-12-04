"""Authenticated WebSocket ticket endpoint and real-time WS channels."""

from fastapi import APIRouter, Depends, Query, WebSocket, WebSocketDisconnect, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.modules.auth.dependencies import get_current_user
from app.modules.organizations.models import OrganizationMembership
from app.modules.users.models import User
from app.realtime.manager import realtime_manager

router = APIRouter(tags=["realtime"])


class WsTicketResponse(BaseModel):
    """Single-use WebSocket handshake ticket."""

    ticket: str
    expires_in_seconds: int = 30


@router.post("/auth/ws-ticket", response_model=WsTicketResponse)
def issue_ws_ticket(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> WsTicketResponse:
    """Issue a 30-second single-use ticket for authenticated WebSocket connections."""
    org_ids = {
        row.organization_id
        for row in db.query(OrganizationMembership)
        .filter(
            OrganizationMembership.user_id == current_user.id,
            OrganizationMembership.is_active.is_(True),
        )
        .all()
    }
    ticket = realtime_manager.issue_ticket(user_id=current_user.id, org_ids=org_ids)
    return WsTicketResponse(ticket=ticket)


async def _handle_ws(websocket: WebSocket, channel: str, ticket: str | None) -> None:
    resolved = realtime_manager.consume_ticket(ticket)
    if resolved is None:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    conn = await realtime_manager.connect(websocket, channel=channel, ticket=resolved)
    try:
        await websocket.send_json({"type": "connected", "channel": channel})
        while True:
            msg = await websocket.receive_text()
            if msg == "ping":
                await websocket.send_json({"type": "pong"})
    except WebSocketDisconnect:
        realtime_manager.disconnect(conn)
    except Exception:
        realtime_manager.disconnect(conn)


@router.websocket("/ws/dashboard")
async def ws_dashboard(
    websocket: WebSocket,
    ticket: str | None = Query(default=None),
) -> None:
    """Authenticated real-time dashboard update stream."""
    await _handle_ws(websocket, "dashboard", ticket)


@router.websocket("/ws/transactions")
async def ws_transactions(
    websocket: WebSocket,
    ticket: str | None = Query(default=None),
) -> None:
    """Authenticated real-time transaction update stream."""
    await _handle_ws(websocket, "transactions", ticket)

