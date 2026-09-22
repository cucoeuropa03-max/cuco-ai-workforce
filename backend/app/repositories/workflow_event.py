"""WorkflowEvent persistence — append-only timeline."""
from __future__ import annotations

from abc import ABC, abstractmethod

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.workflow_event import WorkflowEvent


class WorkflowEventRepository(ABC):
    @abstractmethod
    def create(self, db: Session, event: WorkflowEvent) -> WorkflowEvent: ...

    @abstractmethod
    def list_by_workflow(self, db: Session, workflow_id: int) -> list[WorkflowEvent]: ...

    @abstractmethod
    def list_by_case(self, db: Session, case_id: int) -> list[WorkflowEvent]: ...


class SQLAlchemyWorkflowEventRepository(WorkflowEventRepository):
    def create(self, db: Session, event: WorkflowEvent) -> WorkflowEvent:
        db.add(event)
        db.flush()
        return event

    def list_by_workflow(self, db: Session, workflow_id: int) -> list[WorkflowEvent]:
        stmt = (
            select(WorkflowEvent)
            .where(WorkflowEvent.workflow_id == workflow_id)
            .order_by(WorkflowEvent.id)
        )
        return list(db.scalars(stmt))

    def list_by_case(self, db: Session, case_id: int) -> list[WorkflowEvent]:
        stmt = (
            select(WorkflowEvent)
            .where(WorkflowEvent.case_id == case_id)
            .order_by(WorkflowEvent.id)
        )
        return list(db.scalars(stmt))
