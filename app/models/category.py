"""
Category model.

Why this model exists:
    Products are grouped into categories (e.g. "Cement", "Hand Tools",
    "Dairy") for browsing, reporting, and (later) AI features like
    category-level demand forecasting. Categories support one level of
    self-reference (`parent_id`) so a shop can optionally organize
    subcategories (e.g. "Hand Tools" -> "Wrenches"), which is common enough
    in retail to support now without building a deep, complex tree feature.
"""

from typing import TYPE_CHECKING
import uuid

from sqlalchemy import ForeignKey, Index, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.mixins import SoftDeleteMixin, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.business import Business
    from app.models.product import Product


class Category(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    """A grouping for products, optionally nested one level (parent/child)."""

    __tablename__ = "categories"
    __table_args__ = (
        # Category names should be unique within a business (no two
        # "Cement" categories for the same shop), but the same name is
        # fine for two different businesses.
        UniqueConstraint("business_id", "name", name="uq_categories_business_name"),
        # No standalone business_id index — the unique constraint above
        # already indexes business_id as its leading column.
        # parent_id has no other index and is queried directly when
        # fetching a category's children (self-referential lookups), so it
        # needs its own index — Postgres does not auto-index foreign keys.
        Index("ix_categories_parent_id", "parent_id"),
    )

    business_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("businesses.id", ondelete="CASCADE"),
        nullable=False,
    )
    # Self-referential FK for subcategories. Nullable because top-level
    # categories have no parent. ON DELETE SET NULL: removing a parent
    # category should "promote" its children to top-level, not delete them.
    parent_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("categories.id", ondelete="SET NULL"),
        nullable=True,
    )

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(String(1000), nullable=True)

    # --- Relationships ---
    business: Mapped["Business"] = relationship(back_populates="categories")

    parent: Mapped["Category | None"] = relationship(
        back_populates="children", remote_side="Category.id"
    )
    children: Mapped[list["Category"]] = relationship(back_populates="parent")

    products: Mapped[list["Product"]] = relationship(back_populates="category")

    def __repr__(self) -> str:
        return f"<Category id={self.id} name={self.name!r}>"
