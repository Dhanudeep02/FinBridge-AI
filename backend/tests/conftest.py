"""Pytest fixtures providing isolated relational DB sessions and TestClient."""

from collections.abc import Generator

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import get_settings
from app.database.base import Base
import app.database.models  # noqa: F401
from app.database.session import get_db
from app.main import create_app
import app.events.models  # noqa: F401
import app.modules.ai.models  # noqa: F401
import app.modules.auth.models  # noqa: F401
import app.modules.business.models  # noqa: F401
import app.modules.expenses.models  # noqa: F401
import app.modules.finance.models  # noqa: F401
import app.modules.inclusion.models  # noqa: F401
import app.modules.notifications.models  # noqa: F401
import app.modules.organizations.models  # noqa: F401
import app.modules.payments.models  # noqa: F401
import app.modules.users.models  # noqa: F401


@pytest.fixture()
def db_session(monkeypatch: pytest.MonkeyPatch) -> Generator[Session, None, None]:
    """Provide an isolated in-memory SQLite relational DB with all schema tables."""
    monkeypatch.setenv("JWT_SECRET_KEY", "test-only-ephemeral-jwt-secret-key-32chars")
    monkeypatch.setenv("PAYMENT_WEBHOOK_SECRET", "test-only-webhook-secret-32chars")
    get_settings.cache_clear()

    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    testing_session = sessionmaker(bind=engine, autocommit=False, autoflush=False)
    session = testing_session()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()
        get_settings.cache_clear()


@pytest.fixture()
def client(db_session: Session) -> Generator[TestClient, None, None]:
    """FastAPI TestClient wired to the isolated test DB session."""
    app = create_app()

    def _override_get_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()

