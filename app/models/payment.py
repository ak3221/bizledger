"""
Payment model.

Why this model exists:
    Records money received from a Customer. Deliberately NOT required to
    link to a specific Invoice — a customer can make an advance/on-account
    payment before any invoice exists, or a single payment can be intended
    to cover a customer's overall balance rather than one document. When a
    payment IS for a specific invoice, `invoice_id` links it, and
    application logic (later milestone) updates Invoice.paid_amount and
    status accordingly.
"""

from decimal import Decimal
from typing import TYPE_CHECKING
from datetime import date
import uuid

from sqlalchemy import CheckConstraint, Date, ForeignKey, Index, Numeric, String
from sqlalchemy import Enum as SQLEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.enums import PaymentMethod
from app.models.mixins import SoftDeleteMixin, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.business import Business
    from app.models.customer import Customer
    from app.models.invoice import Invoice
    from app.models.user import User


class Payment(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    """Money received from a Customer, optionally applied to a specific Invoice."""

    __tablename__ = "payments"
    __table_args__ = (
        # No standalone business_id index — ix_payments_business_customer
        # below already indexes business_id as its leading column.
        Index("ix_payments_business_customer", "business_id", "customer_id"),
        Index("ix_payments_invoice_id", "invoice_id"),
        # received_by_user_id had no index — needed for "payments recorded
        # by this staff member" audit queries.
        Index("ix_payments_received_by_user_id", "received_by_user_id"),
        # A payment of zero or negative amount isn't a real payment.
        CheckConstraint("amount > 0", name="ck_payments_amount_positive"),
    )

    business_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("businesses.id", ondelete="CASCADE"),
        nullable=False,
    )
    # Every payment must be attributed to a customer. RESTRICT: don't allow
    # hard-deleting a customer that has payment history.
    customer_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("customers.id", ondelete="RESTRICT"),
        nullable=False,
    )
    # Optional link to a specific invoice. SET NULL: if the invoice is ever
    # removed, the payment record (money that was actually received) must
    # still exist for the business's financial history — it just becomes
    # an unapplied/on-account payment.
    invoice_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("invoices.id", ondelete="SET NULL"),
        nullable=True,
    )
    # Audit trail: which staff member recorded this payment.
    received_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    payment_method: Mapped[PaymentMethod] = mapped_column(
        SQLEnum(PaymentMethod, name="payment_method_enum", native_enum=True),
        nullable=False,
        default=PaymentMethod.CASH,
    )
    payment_date: Mapped[date] = mapped_column(Date, nullable=False)
    # e.g. a cheque number or bank transaction reference.
    reference_number: Mapped[str | None] = mapped_column(String(100), nullable=True)
    notes: Mapped[str | None] = mapped_column(String(1000), nullable=True)

    # --- Relationships ---
    business: Mapped["Business"] = relationship(back_populates="payments")
    customer: Mapped["Customer"] = relationship(back_populates="payments")
    invoice: Mapped["Invoice | None"] = relationship(back_populates="payments")
    received_by_user: Mapped["User | None"] = relationship(
        back_populates="received_payments", foreign_keys=[received_by_user_id]
    )

    def __repr__(self) -> str:
        return f"<Payment id={self.id} amount={self.amount} method={self.payment_method}>"
