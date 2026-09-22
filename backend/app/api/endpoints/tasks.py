"""Placeholder endpoint for /tasks (Phase 0 -> 501 Not Implemented)."""
from fastapi import APIRouter
from fastapi.responses import JSONResponse

router = APIRouter()


@router.get("/tasks", tags=["tasks"])
def tasks() -> JSONResponse:
    return JSONResponse(status_code=501, content={"detail": "Not Implemented", "endpoint": "/tasks"})
