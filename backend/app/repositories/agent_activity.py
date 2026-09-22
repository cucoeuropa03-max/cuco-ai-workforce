"""AgentActivity persistence."""
from __future__ import annotations

from abc import ABC, abstractmethod

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.agent_activity import AgentActivity


class AgentActivityRepository(ABC):
    @abstractmethod
    def create(self, db: Session, activity: AgentActivity) -> AgentActivity: ...

    @abstractmethod
    def list(self, db: Session, *, skip: int, limit: int, agent_id: int | None, case_id: int | None) -> tuple[list[AgentActivity], int]: ...


class SQLAlchemyAgentActivityRepository(AgentActivityRepository):
    def create(self, db: Session, activity: AgentActivity) -> AgentActivity:
        db.add(activity)
        db.flush()
        return activity

    def list(self, db: Session, *, skip: int = 0, limit: int = 50, agent_id: int | None = None, case_id: int | None = None) -> tuple[list[AgentActivity], int]:
        conditions = [AgentActivity.deleted_at.is_(None)]
        if agent_id is not None:
            conditions.append(AgentActivity.agent_id == agent_id)
        if case_id is not None:
            conditions.append(AgentActivity.case_id == case_id)
        total = db.scalar(select(func.count()).select_from(AgentActivity).where(*conditions)) or 0
        stmt = select(AgentActivity).where(*conditions).order_by(AgentActivity.id.desc()).offset(skip).limit(limit)
        return list(db.scalars(stmt)), total
