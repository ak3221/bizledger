"""
InvoiceItem model.

Why this model exists:
    A single line on an Invoice: "5 units of Product X at price Y". Kept as
    its own table (rather than a JSON column on Invoice) so each line is
    individually queryable — needed for reports like "best-selling
    products" and, later, AI features like demand forecasting.

Why no SoftDeleteMixin here (deliberate exception to the rest of the schema):
    Every other business-owned entity gets soft-deleted because other rows
    might still reference it historically. An InvoiceItem has the opposite
    relationship: nothing references it, and it has no meaning outside its
    parent Invoice. If the invoice itself is soft-deleted, its items are
    considered deleted along with it (the application filters by the
    parent's deleted_at). If a line item is removed while editing a draft
    invoice, a hard delete is appropriate — there's no independent history
    to preserve for a line that never should have existed. This keeps
    Invoice.items a true owned/composed collection (cascade="all,
    delete-orphan"), which soft-delete would fight against.

    business_id is intentionally NOT duplicated on this table. It's
    reachable via invoice.business_id, and an InvoiceItem never exists
    without its Invoice, so repeating the FK here would just be redundant
    data that could drift out of sync.
"""

from decimal import Decimal
from typing import TYPE_CHECKING
import uuid

from sqlalchemy import CheckConstraint, ForeignKey, Index, Integer, Numeric
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.invoice import Invoice
    from app.models.product import Product


class InvoiceItem(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """A single product line within an Invoice."""

    __tablename__ = "invoice_items"
    __table_args__ = (
        Index("ix_invoice_items_invoice_id", "invoice_id"),
        Index("ix_invoice_items_product_id", "product_id"),
        # A zero/negative quantity line doesn't make sense on an invoice.
        CheckConstraint("quantity > 0", name="ck_invoice_items_quantity_positive"),
        CheckConstraint("unit_price >= 0", name="ck_invoice_items_unit_price_non_negative"),
        CheckConstraint(
            "discount_amount >= 0", name="ck_invoice_items_discount_amount_non_negative"
        ),
        CheckConstraint("tax_amount >= 0", name="ck_invoice_items_tax_amount_non_negative"),
        CheckConstraint("line_total >= 0", name="ck_invoice_items_line_total_non_negative"),
    )

    invoice_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("invoices.id", ondelete="CASCADE"),
        nullable=False,
    )
    # RESTRICT: a product referenced by historical invoice lines cannot be
    # hard-deleted — it should be soft-deleted (Product.deleted_at /
    # is_active) instead, which keeps this FK — and the historical line —
    # intact.
    product_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("products.id", ondelete="RESTRICT"),
        nullable=False,
    )

    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    discount_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, default=Decimal("0")
    )
    tax_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, default=Decimal("0")
    )
    # (quantity * unit_price) - discount_amount + tax_amount, computed by
    # application logic at write time rather than as a DB-generated column,
    # to keep the calculation visible and testable in Python.
    line_total: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)

    # --- Relationships ---
    invoice: Mapped["Invoice"] = relationship(back_populates="items")
    product: Mapped["Product"] = relationship(back_populates="invoice_items")

    def __repr__(self) -> str:
        return f"<InvoiceItem id={self.id} product_id={self.product_id} qty={self.quantity}>"
