"""
Centralized application configuration.

Why this file exists:
    Hardcoding values like database URLs or debug flags directly in code is a
    common source of bugs and security leaks (e.g. committing a password to
    Git). Instead, every configurable value is declared here as a typed
    field and its real value is injected via environment variables (.env).

    This gives us:
    - A single source of truth for configuration.
    - Type-checked, validated settings (Pydantic will raise a clear error at
      startup if something is missing or malformed, instead of failing
      later with a confusing runtime error).
    - Easy overrides per environment (dev/staging/prod) without touching code.
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed application settings, populated from environment variables."""

    # --- Application ---
    PROJECT_NAME: str = "BizLedger"
    ENVIRONMENT: str = "development"  # development | staging | production
    DEBUG: bool = True
    API_V1_PREFIX: str = "/api/v1"

    # --- Database ---
    DATABASE_URL: str

    # --- Logging ---
    LOG_LEVEL: str = "INFO"

    # --- Security (not used until the Authentication milestone) ---
    SECRET_KEY: str = "change_me_to_a_random_secret_key"

    # Tells pydantic-settings where to load environment variables from,
    # and to ignore any extra/unknown variables found in the .env file.
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """
    Returns a cached Settings instance.

    Why @lru_cache:
        Reading and validating environment variables on every request would
        be wasteful. Settings don't change while the app is running, so we
        build the Settings object once and reuse it everywhere via
        dependency injection (see app/main.py and app/db/session.py).
    """
    return Settings()
