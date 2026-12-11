"""Application settings loaded strictly from environment variables."""

from functools import lru_cache
from typing import Annotated

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    """Typed runtime configuration for the FinBridge AI backend."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "FinBridge AI API"
    app_env: str = "development"
    app_version: str = "0.1.0"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"

    # Loaded from environment; intentionally has no embedded credentials.
    database_url: str | None = Field(default=None)
    db_echo: bool = False

    @field_validator("database_url", mode="before")
    @classmethod
    def normalize_database_url(cls, value: str | None) -> str | None:
        """Normalize postgres:// or postgresql:// URLs (e.g. Supabase/Render) for psycopg v3."""
        if not value or not isinstance(value, str):
            return value
        cleaned = value.strip()
        if cleaned.startswith("postgres://"):
            return "postgresql+psycopg://" + cleaned[len("postgres://") :]
        if cleaned.startswith("postgresql://"):
            return "postgresql+psycopg://" + cleaned[len("postgresql://") :]
        return cleaned

    # Loaded from environment; intentionally has no default secret.
    jwt_secret_key: str | None = Field(default=None)
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 14
    invite_token_expire_hours: int = 72
    payment_webhook_secret: str | None = Field(default=None)
    google_client_id: str | None = Field(default=None)

    cors_origins: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: [
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:5174",
            "http://127.0.0.1:5174",
        ]
    )

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: str | list[str]) -> list[str]:
        """Parse comma-separated CORS origins from environment strings and reject wildcards."""
        if isinstance(value, str):
            origins = [origin.strip() for origin in value.split(",") if origin.strip()]
        else:
            origins = list(value)
        if any(origin == "*" for origin in origins):
            raise ValueError("Wildcard '*' CORS origin is not allowed when credentials are enabled.")
        return origins

    def get_cors_origins(self) -> list[str]:
        """Return explicit CORS origins, ensuring local Vite and Expo LAN origins work in dev."""
        origins = list(self.cors_origins)
        if self.app_env.strip().lower() == "development":
            for dev_origin in (
                "http://localhost:5173",
                "http://127.0.0.1:5173",
                "http://localhost:5174",
                "http://127.0.0.1:5174",
                "http://localhost:8081",
                "http://127.0.0.1:8081",
                "http://localhost:8082",
                "http://127.0.0.1:8082",
                "http://192.168.1.32:8081",
                "http://192.168.1.32:8082",
                "http://192.168.1.32:5174",
                "http://192.168.1.32:19006",
            ):
                if dev_origin not in origins:
                    origins.append(dev_origin)
        return origins


@lru_cache
def get_settings() -> Settings:
    """Return cached Settings instance."""
    return Settings()

