"""Placeholder endpoint for /settings (Phase 0 -> 501 Not Implemented)."""
from fastapi import APIRouter
from fastapi.responses import JSONResponse

router = APIRouter()


@router.get("/settings", tags=["settings"])
def settings_endpoint() -> JSONResponse:
    return JSONResponse(status_code=501, content={"detail": "Not Implemented", "endpoint": "/settings"})
