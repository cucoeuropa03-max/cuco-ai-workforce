"""AgentLearningProfile persistence — interface + SQLAlchemy implementation."""
from __future__ import annotations

from abc import ABC, abstractmethod

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.agent_learning_profile import AgentLearningProfile


class LearningProfileRepository(ABC):
    @abstractmethod
    def get_by_agent(self, db: Session, agent_id: int) -> AgentLearningProfile | None: ...

    @abstractmethod
    def upsert(self, db: Session, profile: AgentLearningProfile) -> AgentLearningProfile: ...

    @abstractmethod
    def list(self, db: Session) -> list[AgentLearningProfile]: ...


class SQLAlchemyLearningProfileRepository(LearningProfileRepository):
    def get_by_agent(self, db: Session, agent_id: int) -> AgentLearningProfile | None:
        return db.scalar(
            select(AgentLearningProfile).where(
                AgentLearningProfile.agent_id == agent_id,
                AgentLearningProfile.deleted_at.is_(None),
            )
        )

    def upsert(self, db: Session, profile: AgentLearningProfile) -> AgentLearningProfile:
        existing = self.get_by_agent(db, profile.agent_id)
        if existing is None:
            db.add(profile)
            db.flush()
            return profile
        for col in profile.__table__.columns:
            if col.name in ("id", "created_at", "deleted_at", "version"):
                continue
            setattr(existing, col.name, getattr(profile, col.name))
        db.add(existing)
        db.flush()
        return existing

    def list(self, db: Session) -> list[AgentLearningProfile]:
        stmt = select(AgentLearningProfile).where(
            AgentLearningProfile.deleted_at.is_(None)
        )
        return list(db.scalars(stmt))
