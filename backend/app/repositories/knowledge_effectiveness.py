"""KnowledgeEffectiveness persistence — interface + SQLAlchemy implementation."""
from __future__ import annotations

from abc import ABC, abstractmethod

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.enums import EffectivenessStatus
from app.models.knowledge_effectiveness import KnowledgeEffectiveness


class KnowledgeEffectivenessRepository(ABC):
    @abstractmethod
    def create(self, db: Session, evaluation: KnowledgeEffectiveness) -> KnowledgeEffectiveness: ...

    @abstractmethod
    def get(self, db: Session, eval_id: int) -> KnowledgeEffectiveness | None: ...

    @abstractmethod
    def update(self, db: Session, evaluation: KnowledgeEffectiveness) -> KnowledgeEffectiveness: ...

    @abstractmethod
    def list(
        self, db: Session, *, skip: int, limit: int, status: EffectivenessStatus | None
    ) -> tuple[list[KnowledgeEffectiveness], int]: ...


class SQLAlchemyKnowledgeEffectivenessRepository(KnowledgeEffectivenessRepository):
    def create(self, db: Session, evaluation: KnowledgeEffectiveness) -> KnowledgeEffectiveness:
        db.add(evaluation)
        db.flush()
        return evaluation

    def get(self, db: Session, eval_id: int) -> KnowledgeEffectiveness | None:
        return db.scalar(
            select(KnowledgeEffectiveness).where(
                KnowledgeEffectiveness.id == eval_id,
                KnowledgeEffectiveness.deleted_at.is_(None),
            )
        )

    def update(self, db: Session, evaluation: KnowledgeEffectiveness) -> KnowledgeEffectiveness:
        db.add(evaluation)
        db.flush()
        return evaluation

    def list(
        self,
        db: Session,
        *,
        skip: int = 0,
        limit: int = 50,
        status: EffectivenessStatus | None = None,
    ) -> tuple[list[KnowledgeEffectiveness], int]:
        conditions = [KnowledgeEffectiveness.deleted_at.is_(None)]
        if status is not None:
            conditions.append(KnowledgeEffectiveness.status == status)
        total = (
            db.scalar(select(func.count()).select_from(KnowledgeEffectiveness).where(*conditions))
            or 0
        )
        stmt = (
            select(KnowledgeEffectiveness)
            .where(*conditions)
            .order_by(KnowledgeEffectiveness.id.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(db.scalars(stmt)), total
