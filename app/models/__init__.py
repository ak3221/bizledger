"""
Models package.

Why every model is imported here:
    SQLAlchemy relationships in these files reference related classes as
    strings (e.g. Mapped[list["Invoice"]]) to avoid circular imports between
    model files. Those strings are only resolved when SQLAlchemy configures
    its mappers, which requires every model class to have actually been
    imported at least once first.

    Importing them all here means a single `from app.models import Business`
    (or `import app.models`) anywhere in the app guarantees the whole
    mapper configuration is complete. This is also the standard place
    Alembic's `env.py` will import from later so `--autogenerate` can see
    every table.
"""

from app.db.session import Base
from app.models.business import Business
from app.models.category import Category
from app.models.customer import Customer
from app.models.inventory_transaction import InventoryTransaction
from app.models.invoice import Invoice
from app.models.invoice_item import InvoiceItem
from app.models.payment import Payment
from app.models.product import Product
from app.models.supplier import Supplier
from app.models.user import User

__all__ = [
    "Base",
    "Business",
    "User",
    "Customer",
    "Supplier",
    "Category",
    "Product",
    "Invoice",
    "InvoiceItem",
    "Payment",
    "InventoryTransaction",
]
