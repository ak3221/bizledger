"""
User model.

Why this model exists:
    Represents a person who can log into BizLedger and act on behalf of a
    Business (the owner, an admin, or staff). Authentication itself
    (password hashing, JWT issuing) is built in a later milestone — this
    model only defines the data shape, including a `hashed_password` column
    so the schema doesn't need to change when auth is added.

Assumption:
    Each User belongs to exactly one Business (`business_id` is NOT NULL).
    Small/medium businesses in scope here are single-shop tenants; a person
    who runs two shops would simply have two separate User accounts. This
    keeps authorization simple ("is this user's business_id == the resource's
    business_id?") instead of needing a many-to-many membership table. If
    multi-business-per-user is needed later, that's a additive migration
    (a UserBusinessMembership join table), not a breaking change.
"""

from typing import TYPE_CHECKING
import uuid

from sqlalchemy import Boolean, ForeignKey, Index, String
from sqlalchemy import Enum as SQLEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.enums import UserRole
from app.models.mixins import SoftDeleteMixin, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.business import Business
    from app.models.invoice import Invoice
    from app.models.inventory_transaction import InventoryTransaction
    from app.models.payment import Payment


class User(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    """A login account tied to exactly one Business."""

    __tablename__ = "users"
    __table_args__ = (
        Index("ix_users_business_id", "business_id"),
    )

    business_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("businesses.id", ondelete="CASCADE"),
        nullable=False,
    )

    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    # Email is globally unique (not just per-business) because login is by
    # email alone, with no business context selected beforehand.
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UserRole] = mapped_column(
        SQLEnum(UserRole, name="user_role_enum", native_enum=True),
        nullable=False,
        default=UserRole.STAFF,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    # --- Relationships ---
    business: Mapped["Business"] = relationship(back_populates="users")

    # These are audit-trail relationships: "which user recorded this
    # invoice/payment/stock movement?". They are intentionally separate from
    # the resource's own business_id — a resource still belongs to the
    # Business even if we don't know (or lose) which user created it.
    created_invoices: Mapped[list["Invoice"]] = relationship(
        back_populates="created_by_user",
        foreign_keys="Invoice.created_by_user_id",
    )
    received_payments: Mapped[list["Payment"]] = relationship(
        back_populates="received_by_user",
        foreign_keys="Payment.received_by_user_id",
    )
    inventory_transactions: Mapped[list["InventoryTransaction"]] = relationship(
        back_populates="created_by_user",
        foreign_keys="InventoryTransaction.created_by_user_id",
    )

    def __repr__(self) -> str:
        return f"<User id={self.id} email={self.email!r} role={self.role}>"
