"""Agent timeline persistence — interface + SQLAlchemy implementation."""
from abc import ABC, abstractmethod

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.agent_timeline import AgentTimeline


class AgentTimelineRepository(ABC):
    @abstractmethod
    def create(self, db: Session, entry: AgentTimeline) -> AgentTimeline: ...

    @abstractmethod
    def list_by_agent(self, db: Session, employee_id: int) -> list[AgentTimeline]: ...


class SQLAlchemyAgentTimelineRepository(AgentTimelineRepository):
    def create(self, db: Session, entry: AgentTimeline) -> AgentTimeline:
        db.add(entry)
        db.flush()
        return entry

    def list_by_agent(self, db: Session, employee_id: int) -> list[AgentTimeline]:
        return list(
            db.scalars(
                select(AgentTimeline)
                .where(AgentTimeline.employee_id == employee_id)
                .order_by(AgentTimeline.id.desc())
            )
        )
