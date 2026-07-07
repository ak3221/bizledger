"""
Customer API router.

This layer's only jobs: declare routes, validate request shape via
Pydantic (handled automatically by FastAPI's parameter/body typing), call
the service layer, and shape the HTTP response (status codes, response
models). All business logic lives in CustomerService — this file should
stay readable as "here's what each endpoint does", not "here's how it works".

Domain errors raised by the service (NotFoundError, ConflictError) are not
caught here — they propagate to the global exception handler registered
in app/main.py, which converts them into proper HTTP responses.
"""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response, status

from app.api.deps import get_current_business_id, get_customer_service
from app.schemas.common import Page
from app.schemas.customer import (
    CustomerCreate,
    CustomerResponse,
    CustomerStatusFilter,
    CustomerUpdate,
)
from app.services.customer_service import CustomerService

router = APIRouter(prefix="/customers", tags=["Customers"])

_NOT_FOUND_RESPONSE = {404: {"description": "Customer (or Business) not found"}}
_CONFLICT_RESPONSE = {409: {"description": "Request conflicts with current data"}}


@router.get(
    "",
    response_model=Page[CustomerResponse],
    summary="List customers",
    description=(
        "Lists customers for the current business, with optional search "
        "by name/phone and pagination. Returns only active (non-deleted) "
        "customers by default."
    ),
)
def list_customers(
    service: Annotated[CustomerService, Depends(get_customer_service)],
    business_id: Annotated[uuid.UUID, Depends(get_current_business_id)],
    name: Annotated[
        str | None, Query(description="Filter by customer name (partial, case-insensitive match)")
    ] = None,
    phone: Annotated[
        str | None, Query(description="Filter by phone number (partial match)")
    ] = None,
    status_filter: Annotated[
        CustomerStatusFilter,
        Query(
            alias="status",
            description="Which customers to include: active (default), deleted, or all.",
        ),
    ] = CustomerStatusFilter.ACTIVE,
    page: Annotated[int, Query(ge=1, description="1-indexed page number")] = 1,
    page_size: Annotated[int, Query(ge=1, le=100, description="Results per page (max 100)")] = 20,
) -> Page[CustomerResponse]:
    items, total = service.list_customers(
        business_id,
        name=name,
        phone=phone,
        status_filter=status_filter.value,
        page=page,
        page_size=page_size,
    )
    total_pages = (total + page_size - 1) // page_size
    return Page[CustomerResponse](
        items=items, total=total, page=page, page_size=page_size, total_pages=total_pages
    )


@router.get(
    "/{customer_id}",
    response_model=CustomerResponse,
    summary="Get a customer by ID",
    description=(
        "Fetches a single customer by ID, regardless of soft-delete "
        "status (check the `is_deleted` field in the response)."
    ),
    responses=_NOT_FOUND_RESPONSE,
)
def get_customer(
    customer_id: uuid.UUID,
    service: Annotated[CustomerService, Depends(get_customer_service)],
    business_id: Annotated[uuid.UUID, Depends(get_current_business_id)],
) -> CustomerResponse:
    return service.get_customer(business_id, customer_id)


@router.post(
    "",
    response_model=CustomerResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a customer",
    responses={**_NOT_FOUND_RESPONSE, **_CONFLICT_RESPONSE},
)
def create_customer(
    payload: CustomerCreate,
    service: Annotated[CustomerService, Depends(get_customer_service)],
    business_id: Annotated[uuid.UUID, Depends(get_current_business_id)],
) -> CustomerResponse:
    return service.create_customer(business_id, payload)


@router.put(
    "/{customer_id}",
    response_model=CustomerResponse,
    summary="Update a customer",
    description="Only fields included in the request body are changed.",
    responses={**_NOT_FOUND_RESPONSE, **_CONFLICT_RESPONSE},
)
def update_customer(
    customer_id: uuid.UUID,
    payload: CustomerUpdate,
    service: Annotated[CustomerService, Depends(get_customer_service)],
    business_id: Annotated[uuid.UUID, Depends(get_current_business_id)],
) -> CustomerResponse:
    return service.update_customer(business_id, customer_id, payload)


@router.delete(
    "/{customer_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Soft delete a customer",
    description="Marks the customer as deleted. It will no longer appear in default list results.",
    responses={**_NOT_FOUND_RESPONSE, **_CONFLICT_RESPONSE},
)
def delete_customer(
    customer_id: uuid.UUID,
    service: Annotated[CustomerService, Depends(get_customer_service)],
    business_id: Annotated[uuid.UUID, Depends(get_current_business_id)],
) -> Response:
    service.delete_customer(business_id, customer_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/{customer_id}/restore",
    response_model=CustomerResponse,
    summary="Restore a soft-deleted customer",
    responses={**_NOT_FOUND_RESPONSE, **_CONFLICT_RESPONSE},
)
def restore_customer(
    customer_id: uuid.UUID,
    service: Annotated[CustomerService, Depends(get_customer_service)],
    business_id: Annotated[uuid.UUID, Depends(get_current_business_id)],
) -> CustomerResponse:
    return service.restore_customer(business_id, customer_id)
