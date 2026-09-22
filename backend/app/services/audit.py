"""Audit log service — records and queries immutable history."""
from sqlalchemy.orm import Session

from app.core.logging import request_id_var, user_var
from app.models.audit_log import AuditLog
from app.repositories.audit import AuditRepository, SQLAlchemyAuditRepository


class AuditService:
    def __init__(self, repository: AuditRepository | None = None) -> None:
        self._repo = repository or SQLAlchemyAuditRepository()

    def record(
        self,
        db: Session,
        *,
        entity_type: str,
        entity_id: int,
        action: str,
        before: dict | None = None,
        after: dict | None = None,
        performed_by: str | None = None,
    ) -> AuditLog:
        """Append one audit entry (flushed, committed by the caller)."""
        entry = AuditLog(
            entity_type=entity_type,
            entity_id=entity_id,
            action=action,
            before_data=before,
            after_data=after,
            performed_by=performed_by or user_var.get() or "system",
            request_id=request_id_var.get(),
        )
        return self._repo.create(db, entry)

    def list(
        self,
        db: Session,
        *,
        entity_type: str | None = None,
        entity_id: int | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> tuple[list[AuditLog], int]:
        return self._repo.list(
            db,
            skip=skip,
            limit=limit,
            entity_type=entity_type,
            entity_id=entity_id,
        )

    def get(self, db: Session, audit_id: int) -> AuditLog | None:
        return self._repo.get(db, audit_id)
