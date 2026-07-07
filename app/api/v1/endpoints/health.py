"""
Health check endpoint.

Why this file exists:
    Every production service needs a lightweight endpoint that answers
    "am I alive?" without touching the database or doing real work. This is
    used by:
    - Load balancers / orchestrators (Docker, Kubernetes) to decide if the
      container should receive traffic.
    - Uptime monitors.
    - Simple manual sanity checks during development.

    It deliberately does NOT check the database in this milestone, because
    the database module isn't wired to real models yet. A deeper
    "readiness" check (DB connectivity, etc.) can be added later without
    changing this file's contract.
"""

from fastapi import APIRouter

from app.core.config import get_settings

router = APIRouter()


@router.get("/health", summary="Health check", tags=["Health"])
def health_check() -> dict[str, str]:
    """Returns basic service status information."""
    settings = get_settings()
    return {
        "status": "ok",
        "project": settings.PROJECT_NAME,
        "environment": settings.ENVIRONMENT,
    }
