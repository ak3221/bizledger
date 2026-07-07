"""
Customer model.

Why this model exists:
    A Customer is who a Business sells to and invoices. Customers are
    scoped to a single business (a customer of Shop A is a distinct row
    from a "customer with the same phone number" at Shop B) — this is the
    business-isolation rule applied consistently across the schema.
"""

from decimal import Decimal
from typing import TYPE_CHECKING
import uuid

from sqlalchemy import CheckConstraint, ForeignKey, Index, Numeric, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.mixins import SoftDeleteMixin, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.business import Business
    from app.models.invoice import Invoice
    from app.models.payment import Payment


class Customer(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    """Someone a Business sells products/services to."""

    __tablename__ = "customers"
    __table_args__ = (
        # A phone number should identify one customer within a business,
        # but the same phone number can legitimately belong to different
        # customers across different (unrelated) businesses.
        UniqueConstraint("business_id", "phone", name="uq_customers_business_phone"),
        # NOTE: no standalone index on business_id alone — the unique
        # constraint above already provides an index with business_id as
        # its leading column, which Postgres can use for business_id-only
        # lookups. A separate single-column index would be redundant.
        Index("ix_customers_business_name", "business_id", "name"),
        CheckConstraint("credit_limit >= 0", name="ck_customers_credit_limit_non_negative"),
        # opening_balance is intentionally unconstrained: a negative value
        # is valid (it represents a customer credit / overpayment carried
        # in from before they were onboarded onto BizLedger).
    )

    business_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("businesses.id", ondelete="CASCADE"),
        nullable=False,
    )

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    phone: Mapped[str | None] = mapped_column(String(50), nullable=True)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    address: Mapped[str | None] = mapped_column(String(500), nullable=True)
    # How much unpaid credit this customer is allowed to carry. Enforcing
    # this limit is business logic for a later milestone; the column just
    # needs to exist so invoices/payments can reference it.
    credit_limit: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, default=Decimal("0")
    )
    # Balance the customer owed (or was owed) before they were entered into
    # BizLedger, so historical debts aren't lost during onboarding.
    opening_balance: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, default=Decimal("0")
    )

    # --- Relationships ---
    business: Mapped["Business"] = relationship(back_populates="customers")
    invoices: Mapped[list["Invoice"]] = relationship(back_populates="customer")
    payments: Mapped[list["Payment"]] = relationship(back_populates="customer")

    def __repr__(self) -> str:
        return f"<Customer id={self.id} name={self.name!r}>"
