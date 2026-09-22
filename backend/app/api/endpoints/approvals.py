"""Placeholder endpoint for /approvals (Phase 0 -> 501 Not Implemented)."""
from fastapi import APIRouter
from fastapi.responses import JSONResponse

router = APIRouter()


@router.get("/approvals", tags=["approvals"])
def approvals() -> JSONResponse:
    return JSONResponse(status_code=501, content={"detail": "Not Implemented", "endpoint": "/approvals"})
