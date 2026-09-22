"""Task API — /api/v1/tasks."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.enums import CasePriority, TaskStatus
from app.schemas.audit import AuditRead
from app.schemas.task import TaskCreate, TaskListResponse, TaskRead, TaskUpdate
from app.services.audit import AuditService
from app.services.task import TaskService

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.post("", response_model=TaskRead, status_code=201)
def create_task(payload: TaskCreate, db: Session = Depends(get_db)) -> TaskRead:
    return TaskService().create(db, payload)


@router.get("", response_model=TaskListResponse)
def list_tasks(
    db: Session = Depends(get_db),
    case_id: int | None = None,
    status: TaskStatus | None = None,
    priority: CasePriority | None = None,
    search: str | None = None,
    skip: int = 0,
    limit: int = Query(default=50, le=200),
) -> TaskListResponse:
    items, total = TaskService().list(
        db,
        skip=skip,
        limit=limit,
        case_id=case_id,
        status=status,
        priority=priority,
        search=search,
    )
    return TaskListResponse(items=items, total=total)


@router.get("/{task_id}", response_model=TaskRead)
def get_task(task_id: int, db: Session = Depends(get_db)) -> TaskRead:
    return TaskService().get(db, task_id)


@router.put("/{task_id}", response_model=TaskRead)
def update_task(
    task_id: int, payload: TaskUpdate, db: Session = Depends(get_db)
) -> TaskRead:
    return TaskService().update(db, task_id, payload)


@router.post("/{task_id}/complete", response_model=TaskRead)
def complete_task(task_id: int, db: Session = Depends(get_db)) -> TaskRead:
    return TaskService().complete(db, task_id)


@router.get("/{task_id}/audit", response_model=list[AuditRead])
def task_audit(task_id: int, db: Session = Depends(get_db)) -> list[AuditRead]:
    items, _ = AuditService().list(
        db, entity_type="task", entity_id=task_id, skip=0, limit=500
    )
    return items
