"""Alembic migration environment reading DATABASE_URL from app settings."""

from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from app.core.config import get_settings
from app.database.base import Base
import app.database.models  # noqa: F401  Ensure foundation models register with metadata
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

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def _get_database_url() -> str:
    settings = get_settings()
    if not settings.database_url:
        raise RuntimeError(
            "DATABASE_URL is not configured. Copy backend/.env.example to backend/.env "
            "and set DATABASE_URL before running Alembic migrations."
        )
    return settings.database_url


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    url = _get_database_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    configuration = config.get_section(config.config_ini_section, {})
    configuration["sqlalchemy.url"] = _get_database_url()

    connectable = engine_from_config(
        configuration,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()

