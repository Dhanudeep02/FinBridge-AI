"""Health-check endpoints for liveness and PostgreSQL readiness."""

from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Response, status
from pydantic import BaseModel

from app.core.config import get_settings
from app.database.session import check_database_connection

router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    """Structured health-check payload."""

    status: Literal["ok", "degraded"]
    service: str
    version: str
    environment: str
    database: Literal["connected", "disconnected", "unconfigured"]
    timestamp: datetime


@router.get("/health", response_model=HealthResponse, summary="Application and database health check")
def health_check() -> HealthResponse:
    """Return service metadata and PostgreSQL connectivity status."""
    settings = get_settings()
    db_status = check_database_connection()
    overall: Literal["ok", "degraded"] = "ok" if db_status == "connected" else "degraded"
    return HealthResponse(
        status=overall,
        service=settings.app_name,
        version=settings.app_version,
        environment=settings.app_env,
        database=db_status,
        timestamp=datetime.now(timezone.utc),
    )


@router.get("/health/ready", response_model=HealthResponse, summary="Readiness check requiring PostgreSQL")
def readiness_check(response: Response) -> HealthResponse:
    """Return 200 when PostgreSQL is reachable, otherwise 503 Service Unavailable."""
    payload = health_check()
    if payload.database != "connected":
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return payload

