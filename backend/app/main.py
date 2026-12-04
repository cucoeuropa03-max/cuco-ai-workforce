"""FastAPI application entrypoint.

Run with:  uvicorn app.main:app --app-dir backend --reload
"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

import app.models  # noqa: F401  (registers models on Base.metadata)
from app.api.router import api_router
from app.core.config import settings
from app.core.logging import setup_logging
from app.core.middleware import RequestContextMiddleware
from app.services.errors import (
    ApprovalPayloadError,
    GovernanceViolationException,
    InvalidTransitionError,
    KnowledgeAccessDeniedError,
    NotFoundError,
)

setup_logging()
logger = logging.getLogger(__name__)

_worker = None


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Start/stop the autonomous worker alongside the API process."""
    global _worker
    if settings.WORKER_ENABLED:
        from app.services.worker import AutonomousWorker

        _worker = AutonomousWorker()
        _worker.start()
        logger.info("autonomous worker enabled (approver=%s)", settings.WORKER_APPROVER_EMAIL)
    yield
    if _worker is not None:
        _worker.stop()
        _worker = None


app = FastAPI(
    title=settings.APP_NAME,
    version="0.7.0",
    description="CUCO AI Workforce — Phase 7 Cumora Agent Office & Executive Dashboard.",
    lifespan=lifespan,
)

app.add_middleware(RequestContextMiddleware)
# Allow the Next.js dev server (localhost:3000) to call this API.
# Tighten this to explicit origins before production deployment.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(api_router)


@app.exception_handler(NotFoundError)
async def not_found_handler(_request: Request, exc: NotFoundError) -> JSONResponse:
    return JSONResponse(status_code=404, content={"detail": str(exc)})


@app.exception_handler(InvalidTransitionError)
async def invalid_transition_handler(
    _request: Request, exc: InvalidTransitionError
) -> JSONResponse:
    return JSONResponse(status_code=400, content={"detail": str(exc)})


@app.exception_handler(GovernanceViolationException)
async def governance_violation_handler(
    _request: Request, exc: GovernanceViolationException
) -> JSONResponse:
    return JSONResponse(status_code=403, content={"detail": str(exc)})


@app.exception_handler(ApprovalPayloadError)
async def approval_payload_error_handler(
    _request: Request, exc: ApprovalPayloadError
) -> JSONResponse:
    return JSONResponse(status_code=400, content={"detail": str(exc)})


@app.exception_handler(KnowledgeAccessDeniedError)
async def knowledge_access_denied_handler(
    _request: Request, exc: KnowledgeAccessDeniedError
) -> JSONResponse:
    return JSONResponse(status_code=403, content={"detail": str(exc)})


@app.get("/", tags=["meta"])
def root() -> dict[str, str]:
    """Basic service metadata."""
    return {"app": settings.APP_NAME, "env": settings.APP_ENV, "status": "ok"}
