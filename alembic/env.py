"""
Alembic environment script.

Why this file is customized (rather than left as the raw template):
    1. `target_metadata` must point at OUR Base.metadata (via
       `app.models`, which imports every model) so that `alembic revision
       --autogenerate` can actually see our tables, columns, indexes, and
       constraints and diff them against the live database.
    2. The database URL is pulled from `app.core.config.get_settings()`
       instead of being hardcoded in alembic.ini, so Alembic always
       connects to the same database as the running application — one
       source of truth (the .env file), not two.
"""

from logging.config import fileConfig

from sqlalchemy import engine_from_config, pool

from alembic import context

# Import the app's settings and the full model registry.
#
# Importing `app.models` (rather than just `app.db.session`) is essential:
# it is the module that imports every individual model file (Business,
# User, Customer, ...), which is what actually registers each table on
# `Base.metadata`. Without this import, `Base.metadata` would be empty and
# autogenerate would think every existing table should be dropped.
from app.core.config import get_settings
from app.models import Base

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config

# Interpret the config file for Python logging.
# This line sets up loggers basically.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Override whatever (if anything) is in alembic.ini with the app's real
# configured database URL, so migrations always target the same database
# the FastAPI app itself connects to.
settings = get_settings()
config.set_main_option("sqlalchemy.url", settings.DATABASE_URL)

# target_metadata is what `--autogenerate` diffs the live database
# against. Pointing it at our Base.metadata is what makes autogenerate
# aware of every model in app/models/.
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """
    Run migrations in 'offline' mode — emits SQL to stdout instead of
    executing against a live database. Useful for generating a .sql script
    a DBA can review/run manually, without the app needing DB credentials
    at generation time.
    """
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        # Detect column type changes (e.g. Numeric precision) during
        # autogenerate, not just added/removed columns.
        compare_type=True,
        # Detect changes to server-side defaults.
        compare_server_default=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """
    Run migrations in 'online' mode — connects directly to the database
    and applies migrations. This is the normal path used by
    `alembic upgrade` / `alembic downgrade` / `alembic revision --autogenerate`.
    """
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
            compare_server_default=True,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
