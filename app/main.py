"""
FastAPI application entrypoint.

Why this file exists:
    This is the single place where the FastAPI `app` object is created and
    configured. It is intentionally thin: it wires together configuration,
    logging, and routers, but contains no business logic itself. Business
    logic will live in dedicated modules/services added in later milestones,
    keeping this file stable as the app grows.

Run locally with:
    uvicorn app.main:app --reload
"""

import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.exceptions import BizLedgerError
from app.core.logging import setup_logging

settings = get_settings()

# Logging must be configured before anything else logs a message.
setup_logging()
logger = logging.getLogger(__name__)

app = FastAPI(
    title=settings.PROJECT_NAME,
    debug=settings.DEBUG,
)


@app.exception_handler(BizLedgerError)
def handle_bizledger_error(request: Request, exc: BizLedgerError) -> JSONResponse:
    """
    Translates domain-level exceptions (raised by any service layer) into
    HTTP responses. Registering this ONE handler on the base class means
    every current and future subclass (NotFoundError, ConflictError, and
    whatever a later module adds) is handled automatically — no service
    module needs FastAPI-specific error handling of its own.
    """
    logger.info("Domain error on %s %s: %s", request.method, request.url.path, exc.message)
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.message})


@app.on_event("startup")
def on_startup() -> None:
    logger.info("%s starting up in '%s' mode", settings.PROJECT_NAME, settings.ENVIRONMENT)


@app.on_event("shutdown")
def on_shutdown() -> None:
    logger.info("%s shutting down", settings.PROJECT_NAME)


# All versioned API routes are mounted under settings.API_V1_PREFIX (/api/v1).
app.include_router(api_router, prefix=settings.API_V1_PREFIX)
