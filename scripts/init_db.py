"""
init_db.py — first-time database setup for a fresh environment.

Why this script exists:
    A new developer (or a fresh deployment) needs a fast, reliable way to
    go from "PostgreSQL database exists but is empty" to "schema is fully
    up to date" without memorizing Alembic commands. This script wraps
    `alembic upgrade head` and adds a friendly connectivity check and clear
    output, but does NOT bypass Alembic — the migrations remain the single
    source of truth for schema changes, this is just a convenience wrapper.

Why this does NOT call `Base.metadata.create_all()`:
    SQLAlchemy's `create_all()` can create tables directly from the models,
    but doing so would leave Alembic's `alembic_version` table unset — the
    database would have the right tables but Alembic wouldn't know it, so
    the very next `alembic upgrade` would try to create everything again
    and fail. Always going through Alembic (even for the very first setup)
    keeps migration history and actual schema in sync from day one.

Usage:
    python scripts/init_db.py
"""

import logging
import sys
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError

# Allow running this script directly (`python scripts/init_db.py`) by
# adding the project root to sys.path, since it isn't installed as a package.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from app.core.config import get_settings  # noqa: E402
from app.core.logging import setup_logging  # noqa: E402

setup_logging()
logger = logging.getLogger(__name__)


def check_connection(database_url: str) -> None:
    """Fail fast with a clear message if PostgreSQL isn't reachable yet."""
    engine = create_engine(database_url)
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except OperationalError as exc:
        logger.error(
            "Could not connect to the database at the configured DATABASE_URL. "
            "Is PostgreSQL running and does the database exist? "
            "(see README.md 'PostgreSQL Setup')"
        )
        raise SystemExit(1) from exc
    finally:
        engine.dispose()


def main() -> None:
    settings = get_settings()

    logger.info("Checking database connectivity...")
    check_connection(settings.DATABASE_URL)
    logger.info("Connection OK.")

    alembic_cfg = Config(str(PROJECT_ROOT / "alembic.ini"))

    logger.info("Applying all migrations up to 'head'...")
    command.upgrade(alembic_cfg, "head")

    logger.info("Database initialized successfully. Schema is up to date.")


if __name__ == "__main__":
    main()
