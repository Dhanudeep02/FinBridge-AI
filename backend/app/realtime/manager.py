"""Authorized WebSocket ticket store and minimal-payload room broadcaster."""

import asyncio
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import logging
import secrets
from typing import Any
from uuid import UUID

from fastapi import WebSocket

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class WsTicket:
    """Short-lived single-use ticket bound to a user and permitted organizations."""

    user_id: UUID
    org_ids: frozenset[UUID]
    expires_at: datetime


@dataclass
class WsConnection:
    """Active authenticated WebSocket connection metadata."""

    websocket: WebSocket
    channel: str
    user_id: UUID
    org_ids: frozenset[UUID]


class RealtimeManager:
    """Manages WebSocket auth tickets and targeted minimal notifications."""

    def __init__(self) -> None:
        self._tickets: dict[str, WsTicket] = {}
        self._connections: list[WsConnection] = []
        self._loop: asyncio.AbstractEventLoop | None = None

    def set_event_loop(self, loop: asyncio.AbstractEventLoop | None) -> None:
        """Capture running ASGI event loop for sync-to-async broadcasts."""
        self._loop = loop

    def issue_ticket(self, *, user_id: UUID, org_ids: set[UUID], ttl_seconds: int = 30) -> str:
        """Create a single-use short-lived WebSocket handshake ticket."""
        now = datetime.now(timezone.utc)
        # Prune expired tickets opportunistically.
        expired = [k for k, v in self._tickets.items() if v.expires_at <= now]
        for key in expired:
            self._tickets.pop(key, None)

        token = secrets.token_urlsafe(32)
        self._tickets[token] = WsTicket(
            user_id=user_id,
            org_ids=frozenset(org_ids),
            expires_at=now + timedelta(seconds=ttl_seconds),
        )
        return token

    def consume_ticket(self, token: str | None) -> WsTicket | None:
        """Validate and immediately consume a single-use WebSocket ticket."""
        if not token:
            return None
        ticket = self._tickets.pop(token, None)
        if ticket is None:
            return None
        if ticket.expires_at <= datetime.now(timezone.utc):
            return None
        return ticket

    async def connect(self, websocket: WebSocket, *, channel: str, ticket: WsTicket) -> WsConnection:
        """Accept an authenticated WebSocket and register it."""
        self._loop = asyncio.get_running_loop()
        await websocket.accept()
        conn = WsConnection(
            websocket=websocket,
            channel=channel,
            user_id=ticket.user_id,
            org_ids=ticket.org_ids,
        )
        self._connections.append(conn)
        return conn

    def disconnect(self, conn: WsConnection) -> None:
        """Remove closed WebSocket connection."""
        if conn in self._connections:
            self._connections.remove(conn)

    async def broadcast_event(
        self,
        *,
        user_id: UUID,
        organization_id: UUID | None,
        payload: dict[str, Any],
    ) -> None:
        """Send minimal update payload only to authorized recipients."""
        stale: list[WsConnection] = []
        for conn in list(self._connections):
            if organization_id is None:
                authorized = conn.user_id == user_id
            else:
                authorized = organization_id in conn.org_ids

            if not authorized:
                continue

            try:
                await conn.websocket.send_json(payload)
            except Exception as exc:  # pragma: no cover - transport disconnect guard
                logger.debug("WebSocket send failed (%s); dropping client.", type(exc).__name__)
                stale.append(conn)

        for conn in stale:
            self.disconnect(conn)

    def publish_from_sync(
        self,
        *,
        user_id: UUID,
        organization_id: UUID | None,
        payload: dict[str, Any],
    ) -> None:
        """Schedule an authorized broadcast from synchronous FastAPI route handlers."""
        if not self._connections:
            return
        loop = self._loop
        if loop is None or loop.is_closed():
            return
        try:
            running = asyncio.get_running_loop()
        except RuntimeError:
            running = None

        coro = self.broadcast_event(
            user_id=user_id,
            organization_id=organization_id,
            payload=payload,
        )
        if running is loop:
            loop.create_task(coro)
        else:
            asyncio.run_coroutine_threadsafe(coro, loop)


realtime_manager = RealtimeManager()

