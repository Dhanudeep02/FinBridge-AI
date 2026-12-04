"""PostgreSQL engine, session lifecycle, and safe connectivity probe."""

from collections.abc import Generator
import logging

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings

logger = logging.getLogger(__name__)

_engine: Engine | None = None
_session_factory: sessionmaker[Session] | None = None


def get_engine() -> Engine | None:
    """Create or return the cached SQLAlchemy engine when DATABASE_URL is configured."""
    global _engine
    settings = get_settings()
    if not settings.database_url:
        return None
    if _engine is None:
        connect_args = (
            {"check_same_thread": False}
            if settings.database_url.startswith("sqlite")
            else {}
        )
        _engine = create_engine(
            settings.database_url,
            echo=settings.db_echo,
            pool_pre_ping=True,
            connect_args=connect_args,
        )
    return _engine


def get_session_factory() -> sessionmaker[Session] | None:
    """Return a configured sessionmaker bound to the PostgreSQL engine."""
    global _session_factory
    engine = get_engine()
    if engine is None:
        return None
    if _session_factory is None:
        _session_factory = sessionmaker(
            bind=engine,
            autocommit=False,
            autoflush=False,
            expire_on_commit=False,
        )
    return _session_factory


def reset_engine_cache() -> None:
    """Dispose cached engine/sessionmaker (useful in tests or config reloads)."""
    global _engine, _session_factory
    if _engine is not None:
        _engine.dispose()
    _engine = None
    _session_factory = None


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a scoped SQLAlchemy session."""
    factory = get_session_factory()
    if factory is None:
        raise RuntimeError("DATABASE_URL is not configured.")
    db = factory()
    try:
        yield db
    finally:
        db.close()


def check_database_connection() -> str:
    """Probe PostgreSQL with SELECT 1 and return 'connected', 'disconnected', or 'unconfigured'."""
    engine = get_engine()
    if engine is None:
        return "unconfigured"
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return "connected"
    except SQLAlchemyError as exc:
        logger.warning("PostgreSQL health probe failed: %s", type(exc).__name__)
        return "disconnected"

