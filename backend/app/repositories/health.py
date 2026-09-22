"""Persistence check used by the health endpoint.

Demonstrates the Clean Architecture layering: Controller -> Service -> Repository.
"""
from sqlalchemy import text
from sqlalchemy.orm import Session


class HealthRepository:
    """Persistence logic for the health check."""

    def ping(self, db: Session) -> bool:
        """Return True when the database is reachable."""
        try:
            db.execute(text("SELECT 1"))
            return True
        except Exception:
            return False
