"""
Customer repository — the data access layer.

Why this layer exists, and what it deliberately does NOT do:
    This class's only job is translating "get/list/create/update a
    customer" into SQLAlchemy queries. It does not decide whether a phone
    number is a duplicate, whether a customer is allowed to be restored,
    or what error message to show — that's the service layer's job
    (app/services/customer_service.py). Keeping query logic isolated here
    means: (a) every query is scoped by business_id in exactly one place,
    which is the actual mechanism behind tenant isolation, and (b) the
    service layer can be unit-tested against a fake/mock repository
    without a real database.

Why this repository commits directly (instead of a separate
Unit-of-Work / commit-at-the-router-layer pattern):
    Every method here touches exactly one Customer row — there's no
    multi-entity transaction to coordinate (unlike, say, a future Invoice
    creation that must also write InvoiceItems and an InventoryTransaction
    atomically). For a single-entity CRUD module, committing here keeps
    the code simple and easy to follow. When a later milestone needs a
    multi-entity transaction, that service will manage the transaction
    boundary itself instead of relying on this pattern.
"""

import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.customer import Customer


class CustomerRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(
        self,
        business_id: uuid.UUID,
        customer_id: uuid.UUID,
        *,
        include_deleted: bool = True,
    ) -> Customer | None:
        """
        Fetch a single customer, scoped to the given business.

        `include_deleted=True` by default: a direct lookup by ID is a
        deliberate, specific request (unlike browsing a list), so a
        soft-deleted customer is still returned — the caller can check
        `.is_deleted` on the result. This also lets the service layer
        find a soft-deleted customer in order to restore it.
        """
        stmt = select(Customer).where(
            Customer.id == customer_id,
            Customer.business_id == business_id,
        )
        if not include_deleted:
            stmt = stmt.where(Customer.deleted_at.is_(None))
        return self.db.execute(stmt).scalar_one_or_none()

    def get_by_phone(
        self,
        business_id: uuid.UUID,
        phone: str,
        *,
        exclude_customer_id: uuid.UUID | None = None,
    ) -> Customer | None:
        """
        Find a customer with this exact phone number within a business,
        regardless of soft-delete status — the DB's unique constraint
        applies to all rows, deleted or not (see the service layer for
        why this matters), so the availability check must match that.

        `exclude_customer_id` lets an update check "does anyone ELSE have
        this phone number" without the customer's own unchanged phone
        number appearing to conflict with itself.
        """
        stmt = select(Customer).where(
            Customer.business_id == business_id,
            Customer.phone == phone,
        )
        if exclude_customer_id is not None:
            stmt = stmt.where(Customer.id != exclude_customer_id)
        return self.db.execute(stmt).scalar_one_or_none()

    def list(
        self,
        business_id: uuid.UUID,
        *,
        name: str | None = None,
        phone: str | None = None,
        status_filter: str = "active",
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Customer], int]:
        """
        List customers for a business with optional search/filtering and
        pagination. Returns (items_for_this_page, total_matching_count).
        """
        stmt = select(Customer).where(Customer.business_id == business_id)

        if status_filter == "active":
            stmt = stmt.where(Customer.deleted_at.is_(None))
        elif status_filter == "deleted":
            stmt = stmt.where(Customer.deleted_at.is_not(None))
        # status_filter == "all" -> no filter on deleted_at at all.

        if name:
            stmt = stmt.where(Customer.name.ilike(f"%{name}%"))
        if phone:
            stmt = stmt.where(Customer.phone.ilike(f"%{phone}%"))

        total = self.db.execute(
            select(func.count()).select_from(stmt.subquery())
        ).scalar_one()

        stmt = (
            stmt.order_by(Customer.name.asc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        items = list(self.db.execute(stmt).scalars().all())

        return items, total

    def create(self, business_id: uuid.UUID, data: dict[str, Any]) -> Customer:
        customer = Customer(business_id=business_id, **data)
        self.db.add(customer)
        self.db.commit()
        self.db.refresh(customer)
        return customer

    def update(self, customer: Customer, data: dict[str, Any]) -> Customer:
        for field_name, value in data.items():
            setattr(customer, field_name, value)
        self.db.commit()
        self.db.refresh(customer)
        return customer

    def soft_delete(self, customer: Customer) -> Customer:
        # A Python-side timestamp is used here (rather than func.now(),
        # which is meant for SQL expressions in Core statements) because
        # we're assigning directly to an already-loaded ORM instance
        # attribute; SQLAlchemy needs an actual Python value to assign,
        # not a SQL function object.
        customer.deleted_at = datetime.now(timezone.utc)
        self.db.commit()
        self.db.refresh(customer)
        return customer

    def restore(self, customer: Customer) -> Customer:
        customer.deleted_at = None
        self.db.commit()
        self.db.refresh(customer)
        return customer
