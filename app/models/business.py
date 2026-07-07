"""
Business model — the tenant root.

Why this model exists:
    BizLedger is multi-tenant: many businesses (a grocery store, a hardware
    shop, an electronics shop, ...) share the same application and database.
    Every other business-owned table (User, Customer, Supplier, Category,
    Product, Invoice, Payment, InventoryTransaction) carries a `business_id`
    foreign key back to this table. This is the entire mechanism behind
    tenant isolation: application-level queries always filter by
    `business_id`, and no query should ever cross that boundary.
"""

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, String
from sqlalchemy import Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.enums import BusinessType
from app.models.mixins import SoftDeleteMixin, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.category import Category
    from app.models.customer import Customer
    from app.models.invoice import Invoice
    from app.models.inventory_transaction import InventoryTransaction
    from app.models.payment import Payment
    from app.models.product import Product
    from app.models.supplier import Supplier
    from app.models.user import User


class Business(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    """A single tenant: one shop/company using BizLedger."""

    __tablename__ = "businesses"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    business_type: Mapped[BusinessType] = mapped_column(
        SQLEnum(BusinessType, name="business_type_enum", native_enum=True),
        nullable=False,
        default=BusinessType.OTHER,
    )
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(50), nullable=True)
    address: Mapped[str | None] = mapped_column(String(500), nullable=True)
    # ISO 4217 currency code (e.g. "USD", "INR"). Kept as a plain string
    # rather than an enum since the list of valid currencies is large and
    # not a business rule we want to hardcode into the schema.
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="USD")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    # --- Relationships ---
    # Every tenant-owned table cascades from Business. `passive_deletes=True`
    # tells SQLAlchemy to let PostgreSQL's ON DELETE CASCADE (declared on
    # each child's business_id FK) do the actual deletion, instead of the
    # ORM loading every child row into memory first. See each child model
    # for why CASCADE is the right choice for business_id specifically.
    users: Mapped[list["User"]] = relationship(
        back_populates="business", cascade="all, delete-orphan", passive_deletes=True
    )
    customers: Mapped[list["Customer"]] = relationship(
        back_populates="business", cascade="all, delete-orphan", passive_deletes=True
    )
    suppliers: Mapped[list["Supplier"]] = relationship(
        back_populates="business", cascade="all, delete-orphan", passive_deletes=True
    )
    categories: Mapped[list["Category"]] = relationship(
        back_populates="business", cascade="all, delete-orphan", passive_deletes=True
    )
    products: Mapped[list["Product"]] = relationship(
        back_populates="business", cascade="all, delete-orphan", passive_deletes=True
    )
    invoices: Mapped[list["Invoice"]] = relationship(
        back_populates="business", cascade="all, delete-orphan", passive_deletes=True
    )
    payments: Mapped[list["Payment"]] = relationship(
        back_populates="business", cascade="all, delete-orphan", passive_deletes=True
    )
    inventory_transactions: Mapped[list["InventoryTransaction"]] = relationship(
        back_populates="business", cascade="all, delete-orphan", passive_deletes=True
    )

    def __repr__(self) -> str:
        return f"<Business id={self.id} name={self.name!r}>"
