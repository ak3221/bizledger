"""
Domain-level exceptions raised by service layers.

Why these exist:
    Service methods should describe *what went wrong in business terms*
    ("this customer doesn't exist", "this phone number is already taken"),
    not in HTTP terms. Raising plain Python exceptions here — instead of
    FastAPI's `HTTPException` — keeps the service layer usable outside of
    a web request (e.g. from a script or a future CLI) and keeps HTTP
    status-code decisions in one place: the exception handler registered
    in app/main.py.

    Every future module (Product, Supplier, Invoice, ...) should raise
    these same exceptions rather than inventing new ones per module, so a
    single exception handler covers the whole API.
"""

from fastapi import status


class BizLedgerError(Exception):
    """Base class for all domain-level errors. Carries the HTTP status code
    that app/main.py's exception handler should respond with, so adding a
    new error type never requires touching main.py."""

    status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR

    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__(message)


class NotFoundError(BizLedgerError):
    """Raised when a requested resource doesn't exist (or doesn't belong
    to the requesting business — from the outside, these look identical,
    which is intentional: we don't want to leak whether a record exists
    in a different tenant)."""

    status_code = status.HTTP_404_NOT_FOUND


class ConflictError(BizLedgerError):
    """Raised when a request conflicts with the current state of the data:
    a duplicate phone number, restoring a customer that isn't deleted,
    deleting a customer that's already deleted, etc."""

    status_code = status.HTTP_409_CONFLICT
