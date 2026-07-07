"""
Product model.

Why this model exists:
    The sellable/stockable item in a Business's catalog — a bag of cement,
    a kilogram of rice, a t-shirt, a phone charger. This is the central
    entity that Category, Supplier, InvoiceItem, and InventoryTransaction
    all revolve around.

Assumption — `current_stock` is a denormalized, cached quantity:
    The "real" source of truth for stock movement is the
    InventoryTransaction ledger (every purchase, sale, adjustment, and
    return is a row there). `current_stock` is a running total kept on the
    Product row purely for fast reads (e.g. "show current stock" on a
    product list without summing the entire transaction history every
    time). It will be maintained by application logic in a later milestone
    whenever an InventoryTransaction is created — not by a database
    trigger, to keep that logic visible and testable in Python.
"""

from decimal import Decimal
from typing import TYPE_CHECKING
import uuid

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.mixins import SoftDeleteMixin, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.business import Business
    from app.models.category import Category
    from app.models.inventory_transaction import InventoryTransaction
    from app.models.invoice_item import InvoiceItem
    from app.models.supplier import Supplier


class Product(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    """A sellable/stockable item in a Business's catalog."""

    __tablename__ = "products"
    __table_args__ = (
        # SKUs are how staff scan/search for products, so they must be
        # unique within a business but may repeat across businesses.
        UniqueConstraint("business_id", "sku", name="uq_products_business_sku"),
        # No standalone business_id index — the unique constraint above
        # already indexes business_id as its leading column.
        Index("ix_products_business_name", "business_id", "name"),
        Index("ix_products_category_id", "category_id"),
        # default_supplier_id had no index at all — needed for "which
        # products should I reorder from this supplier?" queries.
        Index("ix_products_default_supplier_id", "default_supplier_id"),
        CheckConstraint("cost_price >= 0", name="ck_products_cost_price_non_negative"),
        CheckConstraint("selling_price >= 0", name="ck_products_selling_price_non_negative"),
        CheckConstraint("current_stock >= 0", name="ck_products_current_stock_non_negative"),
        CheckConstraint("reorder_level >= 0", name="ck_products_reorder_level_non_negative"),
    )

    business_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("businesses.id", ondelete="CASCADE"),
        nullable=False,
    )
    # Optional: a product may be uncategorized. Deleting a category should
    # not delete its products — just uncategorize them.
    category_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("categories.id", ondelete="SET NULL"),
        nullable=True,
    )
    # Optional "preferred supplier to reorder from". Not a hard requirement
    # since a shop may buy a product from different suppliers over time.
    default_supplier_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("suppliers.id", ondelete="SET NULL"),
        nullable=True,
    )

    sku: Mapped[str] = mapped_column(String(100), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    # e.g. "pcs", "kg", "box", "litre" — free text is enough for now; a
    # fixed unit-of-measure table would be over-engineering at this stage.
    unit: Mapped[str] = mapped_column(String(50), nullable=False, default="pcs")

    cost_price: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, default=Decimal("0")
    )
    selling_price: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, default=Decimal("0")
    )

    current_stock: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    reorder_level: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    # --- Relationships ---
    business: Mapped["Business"] = relationship(back_populates="products")
    category: Mapped["Category | None"] = relationship(back_populates="products")
    default_supplier: Mapped["Supplier | None"] = relationship(back_populates="products")

    invoice_items: Mapped[list["InvoiceItem"]] = relationship(back_populates="product")
    inventory_transactions: Mapped[list["InventoryTransaction"]] = relationship(
        back_populates="product"
    )

    def __repr__(self) -> str:
        return f"<Product id={self.id} sku={self.sku!r} name={self.name!r}>"
