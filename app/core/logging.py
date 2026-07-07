"""
Logging configuration.

Why this file exists:
    print() statements are fine for quick scripts, but a production service
    needs structured, leveled, timestamped logs that can be filtered
    (DEBUG/INFO/WARNING/ERROR) and redirected (console now, log
    aggregators like ELK/CloudWatch later) without changing application code.

    We configure Python's built-in `logging` module once, at startup, and
    every module in the app calls `logging.getLogger(__name__)` to get a
    logger that already has the right format and level.
"""

import logging
import sys

from app.core.config import get_settings


def setup_logging() -> None:
    """
    Configure the root logger for the whole application.

    Called once, at application startup (see app/main.py).
    """
    settings = get_settings()

    log_format = (
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
    )

    logging.basicConfig(
        level=settings.LOG_LEVEL.upper(),
        format=log_format,
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=[logging.StreamHandler(sys.stdout)],
    )

    # Third-party libraries can be noisy at DEBUG level; keep them quieter
    # unless we are specifically debugging them.
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)

    logger = logging.getLogger(__name__)
    logger.info(
        "Logging configured | environment=%s | level=%s",
        settings.ENVIRONMENT,
        settings.LOG_LEVEL.upper(),
    )
