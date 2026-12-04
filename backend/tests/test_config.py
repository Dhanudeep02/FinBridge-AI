"""Tests for environment-driven application configuration and CORS safety."""

from fastapi.testclient import TestClient
from pydantic import ValidationError
import pytest

from app.core.config import Settings


def test_settings_defaults_without_secrets() -> None:
    """Verify Settings initializes safely with no hardcoded database password."""
    settings = Settings(_env_file=None)
    assert settings.app_name == "FinBridge AI API"
    assert settings.api_v1_prefix == "/api/v1"
    assert settings.database_url is None


def test_cors_origins_csv_parsing_and_wildcard_rejection() -> None:
    """Verify comma-separated CORS origins parse cleanly and reject wildcard '*'."""
    settings = Settings(
        _env_file=None,
        cors_origins="http://localhost:5173, http://localhost:5174, http://localhost:8081 ",
    )
    assert settings.cors_origins == [
        "http://localhost:5173",
        "http://localhost:5174",
        "http://localhost:8081",
    ]
    assert "http://127.0.0.1:5174" in settings.get_cors_origins()

    with pytest.raises(ValidationError):
        Settings(_env_file=None, cors_origins="*")


def test_cors_preflight_allows_vite_origin_5174_and_blocks_unknown_origins(
    client: TestClient,
) -> None:
    """Verify CORS allows http://localhost:5174 without wildcards and rejects disallowed origins."""
    preflight = client.options(
        "/api/v1/auth/login",
        headers={
            "Origin": "http://localhost:5174",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "Authorization, Content-Type",
        },
    )
    assert preflight.status_code == 200
    assert preflight.headers.get("access-control-allow-origin") == "http://localhost:5174"
    assert preflight.headers.get("access-control-allow-credentials") == "true"

    bad_preflight = client.options(
        "/api/v1/auth/login",
        headers={
            "Origin": "https://untrusted.example.com",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert bad_preflight.status_code == 400
    assert "access-control-allow-origin" not in bad_preflight.headers


def test_supabase_postgres_url_normalization_and_production_cors() -> None:
    """Verify postgres:// & postgresql:// normalize to psycopg v3 and prod omits localhost CORS."""
    s1 = Settings(
        _env_file=None,
        app_env="production",
        database_url="postgres://user:pass@aws-0-ap-south-1.pooler.supabase.com:5432/postgres",
        cors_origins="https://finbridge-ai.pages.dev",
    )
    assert (
        s1.database_url
        == "postgresql+psycopg://user:pass@aws-0-ap-south-1.pooler.supabase.com:5432/postgres"
    )
    assert s1.get_cors_origins() == ["https://finbridge-ai.pages.dev"]

    s2 = Settings(
        _env_file=None,
        database_url="postgresql://user:pass@db.example.supabase.co:5432/postgres?sslmode=require",
    )
    assert (
        s2.database_url
        == "postgresql+psycopg://user:pass@db.example.supabase.co:5432/postgres?sslmode=require"
    )
