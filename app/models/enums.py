"""
Shared enum types used by multiple models.

Why a separate file:
    Keeping enums out of the model files that use them avoids circular
    imports (e.g. both Product and InventoryTransaction could otherwise need
    to import from each other just to share a status enum) and gives every
    enum a single, easy-to-find definition.

    Each enum inherits from (str, Enum) so values serialize cleanly to JSON
    and compare naturally with plain strings, which keeps API responses and
    tests simple later on.
"""

import enum


class BusinessType(str, enum.Enum):
    """The kind of shop/business using BizLedger. Drives future UI/AI defaults."""

    CONSTRUCTION_MATERIALS = "construction_materials"
    GROCERY = "grocery"
    HARDWARE = "hardware"
    ELECTRONICS = "electronics"
    CLOTHING = "clothing"
    OTHER = "other"


class UserRole(str, enum.Enum):
    """Coarse-grained role within a single business (fine-grained permissions come later)."""

    OWNER = "owner"
    ADMIN = "admin"
    STAFF = "staff"


class InvoiceStatus(str, enum.Enum):
    """Lifecycle of a sales invoice."""

    DRAFT = "draft"
    ISSUED = "issued"
    PARTIALLY_PAID = "partially_paid"
    PAID = "paid"
    OVERDUE = "overdue"
    CANCELLED = "cancelled"


class PaymentMethod(str, enum.Enum):
    CASH = "cash"
    CARD = "card"
    BANK_TRANSFER = "bank_transfer"
    CHEQUE = "cheque"
    OTHER = "other"


class InventoryTransactionType(str, enum.Enum):
    """
    Why these five values:
        PURCHASE / SALE cover normal stock in/out driven by business documents.
        ADJUSTMENT covers manual stock corrections (e.g. stock count fixes,
        damage, theft) that aren't tied to a customer or supplier document.
        RETURN_IN / RETURN_OUT cover customer returns (stock comes back in)
        and supplier returns (stock goes back out) as distinct, reportable
        events rather than being lumped into PURCHASE/SALE.
    """

    PURCHASE = "purchase"
    SALE = "sale"
    ADJUSTMENT = "adjustment"
    RETURN_IN = "return_in"
    RETURN_OUT = "return_out"
