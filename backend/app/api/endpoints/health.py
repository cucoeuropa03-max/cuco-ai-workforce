"""Health check endpoint: GET /health."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.health import HealthResponse
from app.services.health import HealthService

router = APIRouter()


@router.get("/health", response_model=HealthResponse, tags=["health"])
def health(db: Session = Depends(get_db)) -> HealthResponse:
    """Return service + database status."""
    status = HealthService().get_database_status(db)
    return HealthResponse(status=status, database=status)
