"""Task business logic: lifecycle and audit integration."""
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.enums import TaskStatus
from app.models.task import Task
from app.repositories.case import CaseRepository, SQLAlchemyCaseRepository
from app.repositories.task import SQLAlchemyTaskRepository, TaskRepository
from app.schemas.task import TaskCreate, TaskUpdate
from app.services.audit import AuditService
from app.services.errors import InvalidTransitionError, NotFoundError
from app.services.serializers import model_to_dict

_TERMINAL = {TaskStatus.DONE, TaskStatus.CANCELLED}


class TaskService:
    def __init__(
        self,
        repository: TaskRepository | None = None,
        audit_service: AuditService | None = None,
        case_repository: CaseRepository | None = None,
    ) -> None:
        self._repo = repository or SQLAlchemyTaskRepository()
        self._audit = audit_service or AuditService()
        self._case_repo = case_repository or SQLAlchemyCaseRepository()

    def create(self, db: Session, data: TaskCreate) -> Task:
        if self._case_repo.get(db, data.case_id) is None:
            raise NotFoundError("Case", data.case_id)

        task = Task(**data.model_dump())
        task = self._repo.create(db, task)
        self._audit.record(
            db, entity_type="task", entity_id=task.id, action="CREATE",
            after=model_to_dict(task),
        )
        db.commit()
        db.refresh(task)
        return task

    def get(self, db: Session, task_id: int) -> Task:
        return self._get_or_raise(db, task_id)

    def list(self, db: Session, **filters) -> tuple[list[Task], int]:
        return self._repo.list(db, **filters)

    def update(self, db: Session, task_id: int, data: TaskUpdate) -> Task:
        task = self._get_or_raise(db, task_id)
        before = model_to_dict(task)

        changes = {
            k: v for k, v in data.model_dump(exclude_unset=True).items() if v is not None
        }
        new_status = changes.get("status")
        if new_status is not None and new_status != task.status:
            if task.status in _TERMINAL:
                raise InvalidTransitionError(task.status.value, new_status.value)

        for field, value in changes.items():
            setattr(task, field, value)

        self._repo.update(db, task)
        self._audit.record(
            db, entity_type="task", entity_id=task.id, action="UPDATE",
            before=before, after=model_to_dict(task),
        )
        db.commit()
        db.refresh(task)
        return task

    def complete(self, db: Session, task_id: int) -> Task:
        task = self._get_or_raise(db, task_id)
        before = model_to_dict(task)

        if task.status in _TERMINAL:
            raise InvalidTransitionError(task.status.value, TaskStatus.DONE.value)

        task.status = TaskStatus.DONE
        task.completed_at = datetime.now(timezone.utc)

        self._repo.update(db, task)
        self._audit.record(
            db, entity_type="task", entity_id=task.id, action="COMPLETE",
            before=before, after=model_to_dict(task),
        )
        db.commit()
        db.refresh(task)
        return task

    def _get_or_raise(self, db: Session, task_id: int) -> Task:
        task = self._repo.get(db, task_id)
        if task is None:
            raise NotFoundError("Task", task_id)
        return task
