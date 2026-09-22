"""FastAPI application entrypoint.

Run with:  uvicorn app.main:app --app-dir backend --reload
"""
import logging

from fastapi import FastAPI

from app.api.router import api_router
from app.core.config import settings
from app.core.logging import setup_logging
from app.core.middleware import RequestContextMiddleware

setup_logging()
logger = logging.getLogger(__name__)

app = FastAPI(
    title=settings.APP_NAME,
    version="0.1.0",
    description="CUCO AI Workforce — Phase 0 foundation (no business logic).",
)

app.add_middleware(RequestContextMiddleware)
app.include_router(api_router)


@app.get("/", tags=["meta"])
def root() -> dict[str, str]:
    """Basic service metadata."""
    return {"app": settings.APP_NAME, "env": settings.APP_ENV, "status": "ok"}
