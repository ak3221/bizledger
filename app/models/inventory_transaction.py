"""
InventoryTransaction model.

Why this model exists:
    The append-only ledger of every stock movement for a Product: stock
    coming in from a Supplier (PURCHASE), stock going out on an Invoice
    (SALE), manual corrections (ADJUSTMENT), or returns in either direction
    (RETURN_IN / RETURN_OUT). Product.current_stock is a cached total kept
    in sync from this ledger; this table is the source of truth an owner
    could use to reconstruct "how did we end up with this stock level?".

Why `quantity_change` is signed instead of always-positive:
    A single signed integer (+50 for a purchase, -3 for a sale) lets
    `SUM(quantity_change)` directly reconstruct current stock, and lets a
    single ADJUSTMENT type handle both "found 2 extra units" (+2) and
    "2 units damaged" (-2) without needing separate adjustment-in /
    adjustment-out types.
"""

from typing import TYPE_CHECKING
import uuid

from sqlalchemy import CheckConstraint, ForeignKey, Index, Integer, String
from sqlalchemy import Enum as SQLEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.enums import InventoryTransactionType
from app.models.mixins import SoftDeleteMixin, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.business import Business
    from app.models.invoice import Invoice
    from app.models.product import Product
    from app.models.supplier import Supplier
    from app.models.user import User


class InventoryTransaction(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    """An append-only record of a single stock movement for a Product."""

    __tablename__ = "inventory_transactions"
    __table_args__ = (
        # No standalone business_id index — the two composite indexes below
        # both already have business_id as their leading column.
        Index("ix_inventory_transactions_business_product", "business_id", "product_id"),
        # Reporting on stock movement over time (e.g. "this month's purchases")
        # is a very common query, so business_id + created_at is indexed together.
        Index("ix_inventory_transactions_business_created", "business_id", "created_at"),
        # supplier_id, invoice_id, and created_by_user_id had no index at
        # all — needed respectively for "purchase history from this
        # supplier", "stock movement caused by this invoice", and
        # "movements recorded by this staff member" queries.
        Index("ix_inventory_transactions_supplier_id", "supplier_id"),
        Index("ix_inventory_transactions_invoice_id", "invoice_id"),
        Index("ix_inventory_transactions_created_by_user_id", "created_by_user_id"),
        # quantity_change is intentionally NOT constrained to be >= 0 — it's
        # a signed value by design (negative = stock decreasing). It IS
        # constrained to be non-zero, since a zero-quantity movement is a
        # no-op that shouldn't be logged as a transaction.
        CheckConstraint(
            "quantity_change != 0", name="ck_inventory_transactions_quantity_change_nonzero"
        ),
    )

    business_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("businesses.id", ondelete="CASCADE"),
        nullable=False,
    )
    # Every transaction must reference a product. RESTRICT: a product with
    # stock-movement history can't be hard-deleted — soft-delete it instead.
    product_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("products.id", ondelete="RESTRICT"),
        nullable=False,
    )
    # Only meaningful for PURCHASE / RETURN_OUT transactions. SET NULL:
    # keep the stock-movement record even if the supplier is later removed.
    supplier_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("suppliers.id", ondelete="SET NULL"),
        nullable=True,
    )
    # Only meaningful for SALE / RETURN_IN transactions (stock movement
    # tied to a customer invoice). SET NULL for the same audit-trail reason
    # as Payment.invoice_id.
    invoice_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("invoices.id", ondelete="SET NULL"),
        nullable=True,
    )
    # Audit trail: which staff member recorded this movement (especially
    # important for ADJUSTMENT transactions).
    created_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    transaction_type: Mapped[InventoryTransactionType] = mapped_column(
        SQLEnum(
            InventoryTransactionType,
            name="inventory_transaction_type_enum",
            native_enum=True,
        ),
        nullable=False,
    )
    # Signed: positive increases stock (purchase, return_in), negative
    # decreases it (sale, return_out, or a negative adjustment).
    quantity_change: Mapped[int] = mapped_column(Integer, nullable=False)
    notes: Mapped[str | None] = mapped_column(String(1000), nullable=True)

    # --- Relationships ---
    business: Mapped["Business"] = relationship(back_populates="inventory_transactions")
    product: Mapped["Product"] = relationship(back_populates="inventory_transactions")
    supplier: Mapped["Supplier | None"] = relationship(back_populates="inventory_transactions")
    invoice: Mapped["Invoice | None"] = relationship(back_populates="inventory_transactions")
    created_by_user: Mapped["User | None"] = relationship(
        back_populates="inventory_transactions", foreign_keys=[created_by_user_id]
    )

    def __repr__(self) -> str:
        return (
            f"<InventoryTransaction id={self.id} type={self.transaction_type} "
            f"qty_change={self.quantity_change}>"
        )
