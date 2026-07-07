"""
Reusable model mixins.

Why mixins instead of repeating columns in every model:
    Every table in BizLedger needs a UUID primary key, a created_at /
    updated_at pair, and (for most tables) a soft-delete marker. Writing
    those columns out in all 10 model files would mean 10 places to keep in
    sync if the pattern ever changes (e.g. switching timestamp precision).
    Mixins define the pattern once; each model opts in by inheriting from it.

    `Base` itself is NOT defined here — it already exists in
    app/db/session.py as the single source of truth for the declarative
    base, so the engine/session module and the models module both point at
    the same metadata registry.
"""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column


class UUIDPrimaryKeyMixin:
    """
    Gives every model a UUID primary key instead of an auto-incrementing int.

    Why UUID over int IDs:
    - Multi-tenant safety: IDs don't leak information about total row counts
      or let one tenant guess another tenant's record IDs by incrementing.
    - IDs can be generated client-side or in application code before an
      INSERT, which is useful once we add offline-friendly or distributed
      workflows later.
    """

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )


class TimestampMixin:
    """
    Adds created_at / updated_at to a model.

    `server_default=func.now()` (rather than a Python-side default) means
    the timestamp is set by PostgreSQL itself at insert time, so it's
    correct even if multiple app servers have slightly different clocks.
    `onupdate=func.now()` refreshes updated_at automatically on every
    SQLAlchemy-issued UPDATE.
    """

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


class SoftDeleteMixin:
    """
    Adds deleted_at for soft deletes.

    Why soft delete instead of a real DELETE:
        BizLedger is an accounting-adjacent system. A business owner
        "deleting" a customer, product, or invoice should not destroy
        historical records that other rows (past invoices, payments,
        inventory movements) still reference and depend on for correct
        totals and reports. Instead, we mark the row as deleted_at = now()
        and application-level queries filter it out of normal views while
        keeping it available for historical reports and audits.
    """

    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        default=None,
    )

    @property
    def is_deleted(self) -> bool:
        return self.deleted_at is not None
