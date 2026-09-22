"""Task persistence — interface + SQLAlchemy implementation."""
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models.enums import CasePriority, TaskStatus
from app.models.task import Task


class TaskRepository(ABC):
    """Interface for Task persistence (PostgreSQL-ready)."""

    @abstractmethod
    def create(self, db: Session, task: Task) -> Task: ...

    @abstractmethod
    def get(self, db: Session, task_id: int) -> Task | None: ...

    @abstractmethod
    def list(
        self,
        db: Session,
        *,
        skip: int,
        limit: int,
        case_id: int | None,
        status: TaskStatus | None,
        priority: CasePriority | None,
        search: str | None,
    ) -> tuple[list[Task], int]: ...

    @abstractmethod
    def update(self, db: Session, task: Task) -> Task: ...

    @abstractmethod
    def soft_delete(self, db: Session, task: Task) -> Task: ...

    @abstractmethod
    def count_by_status(self, db: Session) -> dict[str, int]: ...


class SQLAlchemyTaskRepository(TaskRepository):
    """SQLAlchemy 2 implementation of :class:`TaskRepository`."""

    def create(self, db: Session, task: Task) -> Task:
        task.task_number = f"TMP-{uuid4().hex[:8]}"
        db.add(task)
        db.flush()
        task.task_number = f"TASK-{datetime.now(timezone.utc).year}-{task.id:04d}"
        return task

    def get(self, db: Session, task_id: int) -> Task | None:
        stmt = select(Task).where(Task.id == task_id, Task.deleted_at.is_(None))
        return db.scalar(stmt)

    def list(
        self,
        db: Session,
        *,
        skip: int = 0,
        limit: int = 50,
        case_id: int | None = None,
        status: TaskStatus | None = None,
        priority: CasePriority | None = None,
        search: str | None = None,
    ) -> tuple[list[Task], int]:
        conditions = [Task.deleted_at.is_(None)]
        if case_id is not None:
            conditions.append(Task.case_id == case_id)
        if status is not None:
            conditions.append(Task.status == status)
        if priority is not None:
            conditions.append(Task.priority == priority)
        if search:
            like = f"%{search}%"
            conditions.append(or_(Task.task_number.ilike(like), Task.title.ilike(like)))

        total = db.scalar(select(func.count()).select_from(Task).where(*conditions)) or 0
        stmt = (
            select(Task)
            .where(*conditions)
            .order_by(Task.id.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(db.scalars(stmt)), total

    def update(self, db: Session, task: Task) -> Task:
        db.add(task)
        db.flush()
        return task

    def soft_delete(self, db: Session, task: Task) -> Task:
        task.deleted_at = datetime.now(timezone.utc)
        db.add(task)
        db.flush()
        return task

    def count_by_status(self, db: Session) -> dict[str, int]:
        rows = db.execute(
            select(Task.status, func.count())
            .where(Task.deleted_at.is_(None))
            .group_by(Task.status)
        ).all()
        return {status.value: count for status, count in rows}
