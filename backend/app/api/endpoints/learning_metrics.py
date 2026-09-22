"""Knowledge effectiveness API — /api/v1/knowledge-effectiveness."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.enums import EffectivenessStatus
from app.schemas.knowledge_effectiveness import (
    KnowledgeEffectivenessListResponse,
    KnowledgeEffectivenessRead,
)
from app.services.knowledge_effectiveness_service import KnowledgeEffectivenessService

router = APIRouter(prefix="/knowledge-effectiveness", tags=["knowledge-effectiveness"])


@router.get("", response_model=KnowledgeEffectivenessListResponse)
def list_evaluations(
    db: Session = Depends(get_db),
    status: EffectivenessStatus | None = None,
    skip: int = 0,
    limit: int = Query(default=50, le=200),
) -> KnowledgeEffectivenessListResponse:
    items, total = KnowledgeEffectivenessService().list(db, skip=skip, limit=limit, status=status)
    return KnowledgeEffectivenessListResponse(items=items, total=total)


@router.get("/{eval_id}", response_model=KnowledgeEffectivenessRead)
def get_evaluation(eval_id: int, db: Session = Depends(get_db)) -> KnowledgeEffectivenessRead:
    return KnowledgeEffectivenessService().get(db, eval_id)


@router.post("/{eval_id}/evaluate", response_model=KnowledgeEffectivenessRead)
def evaluate(eval_id: int, db: Session = Depends(get_db)) -> KnowledgeEffectivenessRead:
    return KnowledgeEffectivenessService().evaluate(db, eval_id)
