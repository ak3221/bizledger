"""
FastAPI dependency-injection wiring for the API layer.

Why get_current_business_id exists, and why it's the ONE function that
will change when Authentication is built:
    BizLedger is multi-tenant, and every customer (and every other
    business-owned entity) must be scoped to a business. Authentication
    hasn't been built yet, so there is no JWT to extract a `business_id`
    claim from. Rather than skip tenant scoping in this milestone, this
    function reads it from a required `X-Business-ID` header — a
    deliberate, temporary placeholder for "the business the current
    request is acting on behalf of".

    When JWT authentication is added, ONLY the body of this function
    changes (decode the token, read its `business_id` claim, verify the
    user belongs to it) — every router, service, and repository already
    takes `business_id` as an explicit parameter, so nothing else in the
    Customer module needs to change.
"""

import uuid
from typing import Annotated

from fastapi import Depends, Header
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.repositories.customer_repository import CustomerRepository
from app.services.customer_service import CustomerService


def get_current_business_id(
    x_business_id: Annotated[
        uuid.UUID,
        Header(
            alias="X-Business-ID",
            description=(
                "The business (tenant) this request acts on behalf of. "
                "Temporary stand-in for a JWT-derived claim until "
                "Authentication is implemented."
            ),
        ),
    ],
) -> uuid.UUID:
    return x_business_id


def get_customer_repository(
    db: Annotated[Session, Depends(get_db)],
) -> CustomerRepository:
    return CustomerRepository(db)


def get_customer_service(
    repository: Annotated[CustomerRepository, Depends(get_customer_repository)],
) -> CustomerService:
    return CustomerService(repository)
