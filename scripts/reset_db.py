"""
reset_db.py — completely wipe and rebuild the database schema.

Why this script exists:
    During local development, it's common to want a guaranteed-clean slate
    (e.g. after experimenting with bad data, or when several migrations
    were edited/squashed and the history no longer matches what's actually
    in the database). This script downgrades all the way to 'base' (empty
    schema) and then upgrades back to 'head', giving a clean, fully
    migrated database in one command.

Why this requires a typed confirmation instead of just a --yes flag:
    This is a destructive, irreversible operation — every table and every
    row is dropped. A typo'd flag or a copy-pasted command run against the
    wrong terminal/database is a realistic way to lose data. Requiring the
    developer to type the literal word "RESET" forces a moment of
    deliberate attention before anything is dropped. `--force` is provided
    for scripted/CI use where that pause isn't possible, but it's opt-in
    and named to make its danger obvious at the call site.

Usage:
    python scripts/reset_db.py            # interactive confirmation
    python scripts/reset_db.py --force    # skip confirmation (CI/scripts only)
"""

import argparse
import logging
import sys
from pathlib import Path

from alembic import command
from alembic.config import Config

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from app.core.config import get_settings  # noqa: E402
from app.core.logging import setup_logging  # noqa: E402

setup_logging()
logger = logging.getLogger(__name__)


def confirm_or_exit(database_url: str) -> None:
    print(f"This will DROP ALL TABLES and DATA in:\n  {database_url}\n")
    answer = input("Type RESET to confirm: ")
    if answer != "RESET":
        logger.info("Aborted. No changes were made.")
        raise SystemExit(0)


def main() -> None:
    parser = argparse.ArgumentParser(description="Reset the BizLedger database.")
    parser.add_argument(
        "--force",
        action="store_true",
        help="Skip the interactive confirmation prompt (for CI/scripted use only).",
    )
    args = parser.parse_args()

    settings = get_settings()

    if not args.force:
        confirm_or_exit(settings.DATABASE_URL)

    alembic_cfg = Config(str(PROJECT_ROOT / "alembic.ini"))

    logger.info("Downgrading to 'base' (dropping all tables)...")
    command.downgrade(alembic_cfg, "base")

    logger.info("Upgrading back to 'head' (recreating schema from migrations)...")
    command.upgrade(alembic_cfg, "head")

    logger.info("Database reset complete. Schema is fresh and up to date.")


if __name__ == "__main__":
    main()
