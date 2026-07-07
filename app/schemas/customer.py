"""
Pydantic schemas for the Customer resource.

Why separate Create / Update / Response schemas instead of one:
    - CustomerCreate: what a client must/may send to create a customer.
    - CustomerUpdate: every field optional, since a client should be able
      to change just one field (e.g. only the phone number) without
      resending the entire resource. This is a deliberate, pragmatic
      choice: the route is exposed as PUT /customers/{id} per the
      milestone spec, but implemented with partial-update semantics
      (only fields the client actually sent are changed) rather than
      strict PUT semantics (which would require the client to resend
      every field every time, including ones they don't want to change).
      This is easy to tighten to strict PUT later if desired.
    - CustomerResponse: what the API returns — includes server-generated
      fields (id, timestamps, soft-delete status) that a client never sends.

    Keeping these separate means a client can never accidentally set
    `id`, `business_id`, or `created_at` by including them in a request
    body — those fields simply don't exist on the input schemas.
"""

import re
import uuid
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, field_validator

# Deliberately permissive: digits, spaces, dashes, parentheses, and an
# optional leading '+'. This accepts common formats like "+1 555-123-4567"
# or "(022) 1234 5678" without forcing a specific country format, since
# BizLedger targets shops that may have customers from anywhere.
_PHONE_PATTERN = re.compile(r"^\+?[0-9\-\s()]{7,20}$")


def _normalize_and_validate_phone(value: str | None) -> str | None:
    """Shared phone validation logic used by both Create and Update schemas."""
    if value is None:
        return None
    value = value.strip()
    if not value:
        # Treat "" and "   " as "no phone provided", not an error.
        return None
    if not _PHONE_PATTERN.match(value):
        raise ValueError(
            "Phone number must be 7-20 characters and contain only digits, "
            "spaces, dashes, parentheses, and an optional leading '+'."
        )
    return value


class CustomerStatusFilter(str, Enum):
    """Which customers a list query should include."""

    ACTIVE = "active"
    DELETED = "deleted"
    ALL = "all"


class CustomerBase(BaseModel):
    name: Annotated[str, Field(min_length=1, max_length=255)]
    phone: Annotated[str | None, Field(default=None, max_length=50)] = None
    email: Annotated[str | None, Field(default=None, max_length=255)] = None
    address: Annotated[str | None, Field(default=None, max_length=500)] = None
    # Matches the DB CheckConstraint (Milestone 2): credit_limit >= 0.
    credit_limit: Annotated[Decimal, Field(default=Decimal("0"), ge=0)] = Decimal("0")
    # Deliberately NOT constrained to >= 0 here, matching the model: a
    # negative opening balance is valid (a customer credit/overpayment
    # carried in from before onboarding).
    opening_balance: Annotated[Decimal, Field(default=Decimal("0"))] = Decimal("0")

    @field_validator("name")
    @classmethod
    def name_must_not_be_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Name cannot be empty or whitespace only.")
        return v

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, v: str | None) -> str | None:
        return _normalize_and_validate_phone(v)


class CustomerCreate(CustomerBase):
    """Payload for POST /customers."""

    pass


class CustomerUpdate(BaseModel):
    """
    Payload for PUT /customers/{id}.

    Every field is optional; only fields explicitly included in the
    request are changed (see the module docstring for why).
    """

    name: Annotated[str | None, Field(default=None, min_length=1, max_length=255)] = None
    phone: Annotated[str | None, Field(default=None, max_length=50)] = None
    email: Annotated[str | None, Field(default=None, max_length=255)] = None
    address: Annotated[str | None, Field(default=None, max_length=500)] = None
    credit_limit: Annotated[Decimal | None, Field(default=None, ge=0)] = None
    opening_balance: Annotated[Decimal | None, Field(default=None)] = None

    @field_validator("name")
    @classmethod
    def name_must_not_be_blank(cls, v: str | None) -> str | None:
        if v is None:
            return v
        v = v.strip()
        if not v:
            raise ValueError("Name cannot be empty or whitespace only.")
        return v

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, v: str | None) -> str | None:
        return _normalize_and_validate_phone(v)


class CustomerResponse(BaseModel):
    """What the API returns for a single customer."""

    # Lets Pydantic read this schema's fields directly off a SQLAlchemy
    # Customer ORM instance (attribute access), rather than requiring the
    # service/router to manually build a dict.
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    business_id: uuid.UUID
    name: str
    phone: str | None
    email: str | None
    address: str | None
    credit_limit: Decimal
    opening_balance: Decimal
    is_deleted: bool
    created_at: datetime
    updated_at: datetime
    deleted_at: datetime | None
