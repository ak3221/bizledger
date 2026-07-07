"""
Invoice model.

Why this model exists:
    A sales invoice issued by a Business to a Customer. Line-item detail
    (which products, quantities, prices) lives in InvoiceItem; this row
    holds the invoice-level totals, status, and identifying info.

Assumption — `paid_amount` is a denormalized running total:
    Like Product.current_stock, this is a cached sum of related Payment
    rows, kept here for fast reads (list views, dashboards) without
    summing payments on every request. It's kept in sync by application
    logic (in a later milestone) whenever a Payment is created against
    this invoice.
"""

from decimal import Decimal
from typing import TYPE_CHECKING
from datetime import date
import uuid

from sqlalchemy import (
    CheckConstraint,
    Date,
    ForeignKey,
    Index,
    Numeric,
    String,
    UniqueConstraint,
)
from sqlalchemy import Enum as SQLEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.enums import InvoiceStatus
from app.models.mixins import SoftDeleteMixin, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.business import Business
    from app.models.customer import Customer
    from app.models.inventory_transaction import InventoryTransaction
    from app.models.invoice_item import InvoiceItem
    from app.models.payment import Payment
    from app.models.user import User


class Invoice(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    """A sales invoice issued by a Business to a Customer."""

    __tablename__ = "invoices"
    __table_args__ = (
        # Invoice numbers are shown to customers and must be unique per
        # business (e.g. "INV-0001"), but two businesses can both have an
        # "INV-0001".
        UniqueConstraint("business_id", "invoice_number", name="uq_invoices_business_number"),
        # No standalone business_id index — the unique constraint above
        # already indexes business_id as its leading column.
        Index("ix_invoices_business_customer", "business_id", "customer_id"),
        Index("ix_invoices_business_date", "business_id", "invoice_date"),
        # created_by_user_id had no index — needed for "invoices created by
        # this staff member" audit queries.
        Index("ix_invoices_created_by_user_id", "created_by_user_id"),
        CheckConstraint("subtotal >= 0", name="ck_invoices_subtotal_non_negative"),
        CheckConstraint("discount_amount >= 0", name="ck_invoices_discount_amount_non_negative"),
        CheckConstraint("tax_amount >= 0", name="ck_invoices_tax_amount_non_negative"),
        CheckConstraint("total_amount >= 0", name="ck_invoices_total_amount_non_negative"),
        CheckConstraint("paid_amount >= 0", name="ck_invoices_paid_amount_non_negative"),
    )

    business_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("businesses.id", ondelete="CASCADE"),
        nullable=False,
    )
    # Every invoice must have a customer. RESTRICT: prevent hard-deleting a
    # customer that has invoice history — soft-delete the customer instead.
    customer_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("customers.id", ondelete="RESTRICT"),
        nullable=False,
    )
    # Audit trail: who created this invoice. Nullable + SET NULL because
    # the invoice must survive even if the user account is later removed.
    created_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    invoice_number: Mapped[str] = mapped_column(String(50), nullable=False)
    invoice_date: Mapped[date] = mapped_column(Date, nullable=False)
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[InvoiceStatus] = mapped_column(
        SQLEnum(InvoiceStatus, name="invoice_status_enum", native_enum=True),
        nullable=False,
        default=InvoiceStatus.DRAFT,
    )

    subtotal: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, default=Decimal("0")
    )
    discount_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, default=Decimal("0")
    )
    tax_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, default=Decimal("0")
    )
    total_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, default=Decimal("0")
    )
    paid_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, default=Decimal("0")
    )

    notes: Mapped[str | None] = mapped_column(String(1000), nullable=True)

    # --- Relationships ---
    business: Mapped["Business"] = relationship(back_populates="invoices")
    customer: Mapped["Customer"] = relationship(back_populates="invoices")
    created_by_user: Mapped["User | None"] = relationship(
        back_populates="created_invoices", foreign_keys=[created_by_user_id]
    )

    # An invoice fully owns its line items: deleting an invoice deletes its
    # items, and an item cannot be "orphaned" outside of an invoice.
    items: Mapped[list["InvoiceItem"]] = relationship(
        back_populates="invoice", cascade="all, delete-orphan", passive_deletes=True
    )
    # Payments are NOT owned by the invoice the same way — a payment can
    # exist as a customer's advance payment with invoice_id = NULL, and an
    # invoice being removed shouldn't destroy the financial record of money
    # received. See Payment.invoice_id for the corresponding ON DELETE SET NULL.
    payments: Mapped[list["Payment"]] = relationship(back_populates="invoice")
    inventory_transactions: Mapped[list["InventoryTransaction"]] = relationship(
        back_populates="invoice"
    )

    def __repr__(self) -> str:
        return f"<Invoice id={self.id} number={self.invoice_number!r} status={self.status}>"
