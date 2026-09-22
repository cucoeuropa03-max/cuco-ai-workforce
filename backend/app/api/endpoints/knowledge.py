"""Knowledge API — /api/v1/knowledge (search, queries, references, publication)."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.enums import KnowledgeQueryStatus
from app.schemas.knowledge import (
    ChangeProposalRequest,
    ChangeProposalResponse,
    KnowledgeQueryListResponse,
    KnowledgeQueryRead,
)
from app.schemas.knowledge_publication import (
    KnowledgePublicationCreate,
    KnowledgePublicationRead,
    KnowledgePublicationRetry,
)
from app.schemas.knowledge_reference import KnowledgeReferenceRead
from app.schemas.knowledge_search import KnowledgeSearchRequest, KnowledgeSearchResult
from app.services.knowledge_service import KnowledgeService

router = APIRouter(prefix="/knowledge", tags=["knowledge"])


@router.post("/search", response_model=KnowledgeSearchResult)
def search_knowledge(
    payload: KnowledgeSearchRequest, db: Session = Depends(get_db)
) -> KnowledgeSearchResult:
    return KnowledgeService().search(db, payload)


@router.get("/queries", response_model=KnowledgeQueryListResponse)
def list_queries(
    db: Session = Depends(get_db),
    case_id: int | None = None,
    agent_id: int | None = None,
    status: KnowledgeQueryStatus | None = None,
    skip: int = 0,
    limit: int = Query(default=50, le=200),
) -> KnowledgeQueryListResponse:
    return KnowledgeService().list_queries(
        db,
        skip=skip,
        limit=limit,
        case_id=case_id,
        agent_id=agent_id,
        status=status,
    )


@router.get("/queries/{query_id}", response_model=KnowledgeQueryRead)
def get_query(query_id: int, db: Session = Depends(get_db)) -> KnowledgeQueryRead:
    return KnowledgeService().get_query(db, query_id)


@router.get("/references/{reference_id}", response_model=KnowledgeReferenceRead)
def get_reference(
    reference_id: int, db: Session = Depends(get_db)
) -> KnowledgeReferenceRead:
    return KnowledgeService().get_reference(db, reference_id)


@router.post("/change-proposals", response_model=ChangeProposalResponse, status_code=201)
def create_change_proposal(
    payload: ChangeProposalRequest, db: Session = Depends(get_db)
) -> ChangeProposalResponse:
    return KnowledgeService().create_change_proposal(db, payload)


@router.post("/publications", response_model=KnowledgePublicationRead, status_code=201)
def create_publication(
    payload: KnowledgePublicationCreate, db: Session = Depends(get_db)
) -> KnowledgePublicationRead:
    return KnowledgeService().publish(db, payload)


@router.get("/publications/{publication_id}", response_model=KnowledgePublicationRead)
def get_publication(
    publication_id: int, db: Session = Depends(get_db)
) -> KnowledgePublicationRead:
    return KnowledgeService().get_publication(db, publication_id)


@router.get("/publications/by-approval/{approval_id}", response_model=KnowledgePublicationRead | None)
def get_publication_by_approval(
    approval_id: int, db: Session = Depends(get_db)
) -> KnowledgePublicationRead | None:
    return KnowledgeService().get_publication_by_approval(db, approval_id)


@router.post("/publications/{publication_id}/retry", response_model=KnowledgePublicationRead)
def retry_publication(
    publication_id: int,
    payload: KnowledgePublicationRetry,
    db: Session = Depends(get_db),
) -> KnowledgePublicationRead:
    return KnowledgeService().retry_publication(
        db, publication_id, payload.actor_type, payload.published_by
    )
