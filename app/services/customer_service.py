"""
Customer service — business rules live here, not in the router or repository.

Responsibilities:
    - Enforcing rules the database can't express alone or shouldn't be
      the first line of defense for (state transitions like
      delete/restore, friendly duplicate-phone errors before hitting a
      raw DB constraint violation).
    - Translating "not found" / "conflict" situations into the domain
      exceptions from app.core.exceptions, which the API layer's
      exception handler turns into HTTP responses.
    - Orchestrating repository calls. This module never imports FastAPI
      or touches HTTP concepts — it could be called from a script, a
      test, or a future CLI just as easily as from a router.
"""

import uuid

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.models.business import Business
from app.models.customer import Customer
from app.repositories.customer_repository import CustomerRepository
from app.schemas.customer import CustomerCreate, CustomerUpdate

_DUPLICATE_PHONE_MESSAGE = "A customer with this phone number already exists for this business."


class CustomerService:
    def __init__(self, repository: CustomerRepository) -> None:
        self.repository = repository

    # --- Reads ---

    def get_customer(self, business_id: uuid.UUID, customer_id: uuid.UUID) -> Customer:
        customer = self.repository.get_by_id(business_id, customer_id, include_deleted=True)
        if customer is None:
            raise NotFoundError(f"Customer '{customer_id}' was not found.")
        return customer

    def list_customers(
        self,
        business_id: uuid.UUID,
        *,
        name: str | None,
        phone: str | None,
        status_filter: str,
        page: int,
        page_size: int,
    ) -> tuple[list[Customer], int]:
        return self.repository.list(
            business_id,
            name=name,
            phone=phone,
            status_filter=status_filter,
            page=page,
            page_size=page_size,
        )

    # --- Writes ---

    def create_customer(self, business_id: uuid.UUID, data: CustomerCreate) -> Customer:
        self._ensure_business_exists(business_id)

        payload = data.model_dump()
        phone = payload.get("phone")
        if phone:
            self._ensure_phone_available(business_id, phone)

        try:
            return self.repository.create(business_id, payload)
        except IntegrityError as exc:
            # Defense in depth: the explicit check above handles the
            # common case, but a race condition (two requests creating
            # the same phone number at the same instant) can only be
            # caught by the database's own unique constraint. We catch
            # that here and translate it into the same friendly error,
            # rather than letting a raw IntegrityError become a 500.
            self.repository.db.rollback()
            raise ConflictError(_DUPLICATE_PHONE_MESSAGE) from exc

    def update_customer(
        self, business_id: uuid.UUID, customer_id: uuid.UUID, data: CustomerUpdate
    ) -> Customer:
        customer = self.get_customer(business_id, customer_id)

        # exclude_unset=True: only fields the client actually sent are
        # changed (see the schema module docstring for why).
        payload = data.model_dump(exclude_unset=True)

        new_phone = payload.get("phone")
        if new_phone and new_phone != customer.phone:
            self._ensure_phone_available(business_id, new_phone, exclude_customer_id=customer.id)

        try:
            return self.repository.update(customer, payload)
        except IntegrityError as exc:
            self.repository.db.rollback()
            raise ConflictError(_DUPLICATE_PHONE_MESSAGE) from exc

    def delete_customer(self, business_id: uuid.UUID, customer_id: uuid.UUID) -> None:
        customer = self.get_customer(business_id, customer_id)
        if customer.is_deleted:
            raise ConflictError(f"Customer '{customer_id}' is already deleted.")
        self.repository.soft_delete(customer)

    def restore_customer(self, business_id: uuid.UUID, customer_id: uuid.UUID) -> Customer:
        customer = self.get_customer(business_id, customer_id)
        if not customer.is_deleted:
            raise ConflictError(f"Customer '{customer_id}' is not deleted.")
        return self.repository.restore(customer)

    # --- Internal helpers ---

    def _ensure_phone_available(
        self,
        business_id: uuid.UUID,
        phone: str,
        *,
        exclude_customer_id: uuid.UUID | None = None,
    ) -> None:
        """
        Note: this checks ALL customers with this phone number, including
        soft-deleted ones. The database's unique constraint on
        (business_id, phone) applies regardless of deleted_at — a phone
        number used by a soft-deleted customer is NOT freed up for reuse.
        This preserves an unambiguous historical link between a phone
        number and the customer record it belonged to, even after
        deletion. If freeing up phone numbers after deletion is desired
        later, that's a deliberate product decision to revisit, not a bug.
        """
        existing = self.repository.get_by_phone(
            business_id, phone, exclude_customer_id=exclude_customer_id
        )
        if existing is not None:
            raise ConflictError(_DUPLICATE_PHONE_MESSAGE)

    def _ensure_business_exists(self, business_id: uuid.UUID) -> None:
        """
        Guards against a nonsensical/invalid X-Business-ID header producing
        a raw foreign-key IntegrityError (which would otherwise look
        identical to a duplicate-phone conflict once caught generically).
        The Business module itself isn't built yet, so this is a minimal,
        direct check rather than a full BusinessRepository.
        """
        db: Session = self.repository.db
        stmt = select(Business.id).where(
            Business.id == business_id, Business.deleted_at.is_(None)
        )
        exists = db.execute(stmt).scalar_one_or_none() is not None
        if not exists:
            raise NotFoundError(f"Business '{business_id}' was not found.")
