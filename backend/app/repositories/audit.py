"""Audit log persistence — interface + SQLAlchemy implementation.

Audit logs are append-only; there is no update or delete path.
"""
from abc import ABC, abstractmethod

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog


class AuditRepository(ABC):
    """Interface for AuditLog persistence."""

    @abstractmethod
    def create(self, db: Session, entry: AuditLog) -> AuditLog: ...

    @abstractmethod
    def get(self, db: Session, audit_id: int) -> AuditLog | None: ...

    @abstractmethod
    def list(
        self,
        db: Session,
        *,
        skip: int,
        limit: int,
        entity_type: str | None,
        entity_id: int | None,
    ) -> tuple[list[AuditLog], int]: ...


class SQLAlchemyAuditRepository(AuditRepository):
    """SQLAlchemy 2 implementation of :class:`AuditRepository`."""

    def create(self, db: Session, entry: AuditLog) -> AuditLog:
        db.add(entry)
        db.flush()
        return entry

    def get(self, db: Session, audit_id: int) -> AuditLog | None:
        return db.scalar(select(AuditLog).where(AuditLog.id == audit_id))

    def list(
        self,
        db: Session,
        *,
        skip: int = 0,
        limit: int = 50,
        entity_type: str | None = None,
        entity_id: int | None = None,
    ) -> tuple[list[AuditLog], int]:
        conditions = []
        if entity_type:
            conditions.append(AuditLog.entity_type == entity_type)
        if entity_id is not None:
            conditions.append(AuditLog.entity_id == entity_id)

        total = (
            db.scalar(select(func.count()).select_from(AuditLog).where(*conditions)) or 0
        )
        stmt = (
            select(AuditLog)
            .where(*conditions)
            .order_by(AuditLog.id.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(db.scalars(stmt)), total
