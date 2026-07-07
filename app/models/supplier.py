"""
Supplier model.

Why this model exists:
    A Supplier is who a Business buys stock from. There is no dedicated
    Purchase/PurchaseOrder model in this milestone (only the 10 models
    listed were requested), so a "stock coming in from a supplier" is
    represented as an InventoryTransaction of type PURCHASE that references
    this Supplier directly. A future milestone can introduce proper
    Purchase/PurchaseItem models (mirroring Invoice/InvoiceItem) without
    breaking this table.
"""

from decimal import Decimal
from typing import TYPE_CHECKING
import uuid

from sqlalchemy import ForeignKey, Index, Numeric, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.mixins import SoftDeleteMixin, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.business import Business
    from app.models.inventory_transaction import InventoryTransaction
    from app.models.product import Product


class Supplier(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    """Someone a Business buys products/stock from."""

    __tablename__ = "suppliers"
    __table_args__ = (
        UniqueConstraint("business_id", "phone", name="uq_suppliers_business_phone"),
        # No standalone business_id index — the unique constraint above
        # already indexes business_id as its leading column.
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
    # Intentionally unconstrained (no CheckConstraint): a negative value is
    # valid — it represents a credit the business is owed by the supplier
    # (e.g. from an overpayment) carried in from before onboarding.
    opening_balance: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, default=Decimal("0")
    )

    # --- Relationships ---
    business: Mapped["Business"] = relationship(back_populates="suppliers")
    # A supplier can be a product's "default/preferred supplier" for reordering.
    products: Mapped[list["Product"]] = relationship(back_populates="default_supplier")
    inventory_transactions: Mapped[list["InventoryTransaction"]] = relationship(
        back_populates="supplier"
    )

    def __repr__(self) -> str:
        return f"<Supplier id={self.id} name={self.name!r}>"
