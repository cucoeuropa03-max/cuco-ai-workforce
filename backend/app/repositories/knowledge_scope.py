"""KnowledgeAccessScope persistence — interface + SQLAlchemy implementation."""
from __future__ import annotations

from abc import ABC, abstractmethod

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.knowledge_access_scope import KnowledgeAccessScope


class KnowledgeScopeRepository(ABC):
    @abstractmethod
    def list_by_agent(self, db: Session, agent_id: int) -> list[KnowledgeAccessScope]: ...

    @abstractmethod
    def get(self, db: Session, agent_id: int, scope_code: str) -> KnowledgeAccessScope | None: ...

    @abstractmethod
    def upsert(self, db: Session, scope: KnowledgeAccessScope) -> KnowledgeAccessScope: ...


class SQLAlchemyKnowledgeScopeRepository(KnowledgeScopeRepository):
    def list_by_agent(self, db: Session, agent_id: int) -> list[KnowledgeAccessScope]:
        stmt = (
            select(KnowledgeAccessScope)
            .where(
                KnowledgeAccessScope.agent_id == agent_id,
                KnowledgeAccessScope.deleted_at.is_(None),
            )
            .order_by(KnowledgeAccessScope.scope_code)
        )
        return list(db.scalars(stmt))

    def get(self, db: Session, agent_id: int, scope_code: str) -> KnowledgeAccessScope | None:
        return db.scalar(
            select(KnowledgeAccessScope).where(
                KnowledgeAccessScope.agent_id == agent_id,
                KnowledgeAccessScope.scope_code == scope_code,
                KnowledgeAccessScope.deleted_at.is_(None),
            )
        )

    def upsert(self, db: Session, scope: KnowledgeAccessScope) -> KnowledgeAccessScope:
        existing = self.get(db, scope.agent_id, scope.scope_code)
        if existing is None:
            db.add(scope)
            db.flush()
            return scope
        existing.can_search = scope.can_search
        existing.can_view_source = scope.can_view_source
        existing.can_propose_change = scope.can_propose_change
        existing.can_publish = scope.can_publish
        db.add(existing)
        db.flush()
        return existing
