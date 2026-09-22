"""KnowledgeQuery persistence — interface + SQLAlchemy implementation."""
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.enums import KnowledgeQueryStatus
from app.models.knowledge_query import KnowledgeQuery


class KnowledgeQueryRepository(ABC):
    @abstractmethod
    def create(self, db: Session, query: KnowledgeQuery) -> KnowledgeQuery: ...

    @abstractmethod
    def update(self, db: Session, query: KnowledgeQuery) -> KnowledgeQuery: ...

    @abstractmethod
    def get(self, db: Session, query_id: int) -> KnowledgeQuery | None: ...

    @abstractmethod
    def list(
        self,
        db: Session,
        *,
        skip: int,
        limit: int,
        case_id: int | None,
        agent_id: int | None,
        status: KnowledgeQueryStatus | None,
    ) -> tuple[list[KnowledgeQuery], int]: ...


class SQLAlchemyKnowledgeQueryRepository(KnowledgeQueryRepository):
    def create(self, db: Session, query: KnowledgeQuery) -> KnowledgeQuery:
        query.query_number = f"TMP-{uuid4().hex[:8]}"
        db.add(query)
        db.flush()
        query.query_number = f"KQ-{datetime.now(timezone.utc).year}-{query.id:04d}"
        return query

    def update(self, db: Session, query: KnowledgeQuery) -> KnowledgeQuery:
        db.add(query)
        db.flush()
        return query

    def get(self, db: Session, query_id: int) -> KnowledgeQuery | None:
        return db.scalar(
            select(KnowledgeQuery).where(
                KnowledgeQuery.id == query_id,
                KnowledgeQuery.deleted_at.is_(None),
            )
        )

    def list(
        self,
        db: Session,
        *,
        skip: int = 0,
        limit: int = 50,
        case_id: int | None = None,
        agent_id: int | None = None,
        status: KnowledgeQueryStatus | None = None,
    ) -> tuple[list[KnowledgeQuery], int]:
        conditions = [KnowledgeQuery.deleted_at.is_(None)]
        if case_id is not None:
            conditions.append(KnowledgeQuery.case_id == case_id)
        if agent_id is not None:
            conditions.append(KnowledgeQuery.agent_id == agent_id)
        if status is not None:
            conditions.append(KnowledgeQuery.status == status)

        total = (
            db.scalar(select(func.count()).select_from(KnowledgeQuery).where(*conditions))
            or 0
        )
        stmt = (
            select(KnowledgeQuery)
            .where(*conditions)
            .order_by(KnowledgeQuery.id.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(db.scalars(stmt)), total
