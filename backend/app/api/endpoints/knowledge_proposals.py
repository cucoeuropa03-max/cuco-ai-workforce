"""Knowledge change proposal API — /api/v1/knowledge-change-proposals."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.enums import KnowledgeProposalStatus
from app.schemas.knowledge_change_proposal import (
    KnowledgeChangeProposalCreate,
    KnowledgeChangeProposalListResponse,
    KnowledgeChangeProposalRead,
    KnowledgeChangeProposalUpdate,
    ProposalSubmit,
)
from app.services.knowledge_change_proposal_service import KnowledgeChangeProposalService

router = APIRouter(prefix="/knowledge-change-proposals", tags=["knowledge-change-proposals"])


@router.get("", response_model=KnowledgeChangeProposalListResponse)
def list_proposals(
    db: Session = Depends(get_db),
    status: KnowledgeProposalStatus | None = None,
    skip: int = 0,
    limit: int = Query(default=50, le=200),
) -> KnowledgeChangeProposalListResponse:
    items, total = KnowledgeChangeProposalService().list(db, skip=skip, limit=limit, status=status)
    return KnowledgeChangeProposalListResponse(items=items, total=total)


@router.get("/{proposal_id}", response_model=KnowledgeChangeProposalRead)
def get_proposal(proposal_id: int, db: Session = Depends(get_db)) -> KnowledgeChangeProposalRead:
    return KnowledgeChangeProposalService().get(db, proposal_id)


@router.put("/{proposal_id}", response_model=KnowledgeChangeProposalRead)
def update_proposal(
    proposal_id: int, payload: KnowledgeChangeProposalUpdate, db: Session = Depends(get_db)
) -> KnowledgeChangeProposalRead:
    return KnowledgeChangeProposalService().update(db, proposal_id, payload)


@router.post("/{proposal_id}/submit-for-approval", response_model=KnowledgeChangeProposalRead)
def submit_proposal(
    proposal_id: int, payload: ProposalSubmit, db: Session = Depends(get_db)
) -> KnowledgeChangeProposalRead:
    return KnowledgeChangeProposalService().submit_for_approval(
        db, proposal_id, actor_type=payload.actor_type, comment=payload.comment
    )


@router.post("/{proposal_id}/publish", response_model=KnowledgeChangeProposalRead)
def publish_proposal(
    proposal_id: int, payload: ProposalSubmit, db: Session = Depends(get_db)
) -> KnowledgeChangeProposalRead:
    return KnowledgeChangeProposalService().publish(
        db, proposal_id, actor_type=payload.actor_type
    )
