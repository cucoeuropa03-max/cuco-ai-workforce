"""Health check business logic."""
from sqlalchemy.orm import Session

from app.repositories.health import HealthRepository


class HealthService:
    """Business logic for the health check."""

    def __init__(self, repository: HealthRepository | None = None) -> None:
        self._repository = repository or HealthRepository()

    def get_database_status(self, db: Session) -> str:
        """Return ``ok`` when the database responds, otherwise ``error``."""
        return "ok" if self._repository.ping(db) else "error"
