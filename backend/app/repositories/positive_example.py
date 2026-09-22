"""PositiveExample persistence — interface + SQLAlchemy implementation."""
from __future__ import annotations

from abc import ABC, abstractmethod

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.positive_example import PositiveExample


class PositiveExampleRepository(ABC):
    @abstractmethod
    def create(self, db: Session, example: PositiveExample) -> PositiveExample: ...

    @abstractmethod
    def list(
        self, db: Session, *, skip: int, limit: int
    ) -> tuple[list[PositiveExample], int]: ...

    @abstractmethod
    def count_by_agent(self, db: Session) -> dict[int, int]: ...


class SQLAlchemyPositiveExampleRepository(PositiveExampleRepository):
    def create(self, db: Session, example: PositiveExample) -> PositiveExample:
        db.add(example)
        db.flush()
        return example

    def list(
        self, db: Session, *, skip: int = 0, limit: int = 50
    ) -> tuple[list[PositiveExample], int]:
        conditions = [PositiveExample.deleted_at.is_(None)]
        total = (
            db.scalar(select(func.count()).select_from(PositiveExample).where(*conditions)) or 0
        )
        stmt = (
            select(PositiveExample)
            .where(*conditions)
            .order_by(PositiveExample.id.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(db.scalars(stmt)), total

    def count_by_agent(self, db: Session) -> dict[int, int]:
        rows = db.execute(
            select(PositiveExample.agent_id, func.count())
            .where(PositiveExample.deleted_at.is_(None), PositiveExample.agent_id.isnot(None))
            .group_by(PositiveExample.agent_id)
        ).all()
        return {agent_id: count for agent_id, count in rows}
