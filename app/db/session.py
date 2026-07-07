"""
Database connection setup.

Why this file exists:
    This module owns exactly three responsibilities:
    1. The SQLAlchemy `engine` — the low-level object that manages the
       actual connection pool to PostgreSQL.
    2. `SessionLocal` — a factory that creates new database sessions
       (a session is a "workspace" for a series of queries/transactions).
    3. `Base` — the declarative base class that every future ORM model
       (Product, Customer, Invoice, ...) will inherit from.

    No models live here. This keeps the module stable — connection setup
    rarely changes — while models will change constantly as the app grows.

    We also define `get_db()`, a FastAPI dependency that hands each
    incoming request its own database session and guarantees it is closed
    afterwards, even if an error occurs. This avoids leaking connections,
    which is a common source of production outages.
"""

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings

settings = get_settings()

# `pool_pre_ping` checks that a pooled connection is still alive before
# using it, preventing "server closed the connection unexpectedly" errors
# after periods of idleness (common with cloud-hosted Postgres).
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
)

# `autoflush=False` and `autocommit=False` give us explicit control over
# when data is sent to the database and when a transaction is committed —
# this is the standard, predictable pattern for web applications.
SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
)


class Base(DeclarativeBase):
    """Base class that all ORM models will inherit from (added in a later milestone)."""

    pass


def get_db() -> Generator[Session, None, None]:
    """
    FastAPI dependency that provides a database session per request.

    Usage (in a later milestone):
        @router.get("/products")
        def list_products(db: Session = Depends(get_db)):
            ...

    The `finally` block guarantees the session is always closed, whether
    the request succeeds or raises an exception.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
