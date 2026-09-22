"""FastAPI application entrypoint.

Run with:  uvicorn app.main:app --app-dir backend --reload
"""
import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

import app.models  # noqa: F401  (registers models on Base.metadata)
from app.api.router import api_router
from app.core.config import settings
from app.core.logging import setup_logging
from app.core.middleware import RequestContextMiddleware
from app.services.errors import InvalidTransitionError, NotFoundError

setup_logging()
logger = logging.getLogger(__name__)

app = FastAPI(
    title=settings.APP_NAME,
    version="0.2.0",
    description="CUCO AI Workforce — Phase 1 Case Management Engine.",
)

app.add_middleware(RequestContextMiddleware)
app.include_router(api_router)


@app.exception_handler(NotFoundError)
async def not_found_handler(_request: Request, exc: NotFoundError) -> JSONResponse:
    return JSONResponse(status_code=404, content={"detail": str(exc)})


@app.exception_handler(InvalidTransitionError)
async def invalid_transition_handler(
    _request: Request, exc: InvalidTransitionError
) -> JSONResponse:
    return JSONResponse(status_code=400, content={"detail": str(exc)})


@app.get("/", tags=["meta"])
def root() -> dict[str, str]:
    """Basic service metadata."""
    return {"app": settings.APP_NAME, "env": settings.APP_ENV, "status": "ok"}
