"""Workflow persistence — interface + SQLAlchemy implementation."""
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.enums import SLALevel, WorkflowState
from app.models.workflow import Workflow


class WorkflowRepository(ABC):
    @abstractmethod
    def create(self, db: Session, workflow: Workflow) -> Workflow: ...

    @abstractmethod
    def get(self, db: Session, workflow_id: int) -> Workflow | None: ...

    @abstractmethod
    def get_by_case(self, db: Session, case_id: int) -> Workflow | None: ...

    @abstractmethod
    def update(self, db: Session, workflow: Workflow) -> Workflow: ...

    @abstractmethod
    def list(
        self,
        db: Session,
        *,
        skip: int,
        limit: int,
        state: WorkflowState | None,
        assigned_agent: str | None,
        sla_level: SLALevel | None,
    ) -> tuple[list[Workflow], int]: ...

    @abstractmethod
    def find_overdue(self, db: Session, now: datetime) -> list[Workflow]: ...

    @abstractmethod
    def soft_delete(self, db: Session, workflow: Workflow) -> Workflow: ...


class SQLAlchemyWorkflowRepository(WorkflowRepository):
    def create(self, db: Session, workflow: Workflow) -> Workflow:
        db.add(workflow)
        db.flush()
        return workflow

    def get(self, db: Session, workflow_id: int) -> Workflow | None:
        return db.scalar(
            select(Workflow).where(
                Workflow.id == workflow_id, Workflow.deleted_at.is_(None)
            )
        )

    def get_by_case(self, db: Session, case_id: int) -> Workflow | None:
        return db.scalar(
            select(Workflow).where(
                Workflow.case_id == case_id, Workflow.deleted_at.is_(None)
            )
        )

    def update(self, db: Session, workflow: Workflow) -> Workflow:
        db.add(workflow)
        db.flush()
        return workflow

    def list(
        self,
        db: Session,
        *,
        skip: int = 0,
        limit: int = 50,
        state: WorkflowState | None = None,
        assigned_agent: str | None = None,
        sla_level: SLALevel | None = None,
    ) -> tuple[list[Workflow], int]:
        conditions = [Workflow.deleted_at.is_(None)]
        if state is not None:
            conditions.append(Workflow.current_state == state)
        if assigned_agent:
            conditions.append(Workflow.assigned_agent == assigned_agent)
        if sla_level is not None:
            conditions.append(Workflow.sla_level == sla_level)

        total = db.scalar(select(func.count()).select_from(Workflow).where(*conditions)) or 0
        stmt = (
            select(Workflow)
            .where(*conditions)
            .order_by(Workflow.id.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(db.scalars(stmt)), total

    def find_overdue(self, db: Session, now: datetime) -> list[Workflow]:
        stmt = select(Workflow).where(
            Workflow.deleted_at.is_(None),
            Workflow.sla_due_at.isnot(None),
            Workflow.sla_due_at <= now,
            Workflow.current_state.notin_(
                [WorkflowState.CLOSED, WorkflowState.REJECTED]
            ),
        )
        return list(db.scalars(stmt))

    def soft_delete(self, db: Session, workflow: Workflow) -> Workflow:
        workflow.deleted_at = datetime.now(timezone.utc)
        db.add(workflow)
        db.flush()
        return workflow
