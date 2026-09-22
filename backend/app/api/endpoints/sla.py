"""SLA API — /api/v1/sla."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.workflow import WorkflowRead
from app.services.workflow import WorkflowEngine

router = APIRouter(prefix="/sla", tags=["sla"])


@router.get("/overdue", response_model=list[WorkflowRead])
def overdue_workflows(db: Session = Depends(get_db)) -> list[WorkflowRead]:
    return WorkflowEngine().overdue(db)
