"""
API v1 router aggregator.

Why this file exists:
    As BizLedger grows, we will have many endpoint modules — customers.py,
    products.py, invoices.py, payments.py, etc. Rather than registering each
    one directly on the FastAPI app (which gets messy fast and couples
    app/main.py to every feature), each endpoint module defines its own
    small `router`, and this file collects them all under one
    `api_router` that app/main.py mounts a single time.

    This also makes API versioning explicit: everything here lives under
    /api/v1, so introducing a /api/v2 later doesn't require touching
    existing v1 code.
"""

from fastapi import APIRouter

from app.api.v1.endpoints import customers, health

api_router = APIRouter()

api_router.include_router(health.router)
api_router.include_router(customers.router)

# Future endpoint modules will be added here, e.g.:
# api_router.include_router(products.router)
