"""Placeholder endpoint for /knowledge (Phase 0 -> 501 Not Implemented)."""
from fastapi import APIRouter
from fastapi.responses import JSONResponse

router = APIRouter()


@router.get("/knowledge", tags=["knowledge"])
def knowledge() -> JSONResponse:
    return JSONResponse(status_code=501, content={"detail": "Not Implemented", "endpoint": "/knowledge"})
