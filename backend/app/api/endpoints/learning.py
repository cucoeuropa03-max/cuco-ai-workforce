"""Placeholder endpoint for /learning (Phase 0 -> 501 Not Implemented)."""
from fastapi import APIRouter
from fastapi.responses import JSONResponse

router = APIRouter()


@router.get("/learning", tags=["learning"])
def learning() -> JSONResponse:
    return JSONResponse(status_code=501, content={"detail": "Not Implemented", "endpoint": "/learning"})
