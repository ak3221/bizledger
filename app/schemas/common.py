"""
Shared, reusable schemas — not specific to any one resource.

Why a generic Page[T] instead of a CustomerPage/ProductPage per module:
    Every list endpoint in BizLedger will need the same pagination shape
    (items + total + page + page_size + total_pages). Writing it once as a
    Pydantic generic means every future module's list endpoint reuses this
    exact wrapper instead of redefining an identical class per resource.
"""

from typing import Generic, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class Page(BaseModel, Generic[T]):
    """A page of results from a list endpoint."""

    items: list[T]
    total: int
    page: int
    page_size: int
    total_pages: int
