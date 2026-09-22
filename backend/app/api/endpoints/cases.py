"""Case API — /api/v1/cases."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.enums import CasePriority, CaseStatus, CaseType, RiskLevel
from app.schemas.audit import AuditRead
from app.schemas.case import (
    CaseAssign,
    CaseCreate,
    CaseListResponse,
    CaseRead,
    CaseUpdate,
)
from app.schemas.knowledge import CaseKnowledgeResponse
from app.schemas.workflow import WorkflowDetailResponse
from app.services.audit import AuditService
from app.services.case import CaseService
from app.services.knowledge_service import KnowledgeService
from app.services.workflow import WorkflowEngine

router = APIRouter(prefix="/cases", tags=["cases"])


@router.post("", response_model=CaseRead, status_code=201)
def create_case(payload: CaseCreate, db: Session = Depends(get_db)) -> CaseRead:
    return CaseService().create(db, payload)


@router.get("", response_model=CaseListResponse)
def list_cases(
    db: Session = Depends(get_db),
    case_type: CaseType | None = None,
    status: CaseStatus | None = None,
    risk_level: RiskLevel | None = None,
    priority: CasePriority | None = None,
    platform: str | None = None,
    search: str | None = None,
    skip: int = 0,
    limit: int = Query(default=50, le=200),
) -> CaseListResponse:
    items, total = CaseService().list(
        db,
        skip=skip,
        limit=limit,
        case_type=case_type,
        status=status,
        risk_level=risk_level,
        priority=priority,
        platform=platform,
        search=search,
    )
    return CaseListResponse(items=items, total=total)


@router.get("/{case_id}", response_model=CaseRead)
def get_case(case_id: int, db: Session = Depends(get_db)) -> CaseRead:
    return CaseService().get(db, case_id)


@router.put("/{case_id}", response_model=CaseRead)
def update_case(
    case_id: int, payload: CaseUpdate, db: Session = Depends(get_db)
) -> CaseRead:
    return CaseService().update(db, case_id, payload)


@router.post("/{case_id}/close", response_model=CaseRead)
def close_case(case_id: int, db: Session = Depends(get_db)) -> CaseRead:
    return CaseService().close(db, case_id)


@router.post("/{case_id}/assign", response_model=CaseRead)
def assign_case(
    case_id: int, payload: CaseAssign, db: Session = Depends(get_db)
) -> CaseRead:
    return CaseService().assign(db, case_id, payload)


@router.get("/{case_id}/audit", response_model=list[AuditRead])
def case_audit(case_id: int, db: Session = Depends(get_db)) -> list[AuditRead]:
    items, _ = AuditService().list(
        db, entity_type="case", entity_id=case_id, skip=0, limit=500
    )
    return items


@router.get("/{case_id}/knowledge", response_model=CaseKnowledgeResponse)
def case_knowledge(case_id: int, db: Session = Depends(get_db)) -> CaseKnowledgeResponse:
    return KnowledgeService().case_knowledge(db, case_id)


@router.get("/{case_id}/workflow", response_model=WorkflowDetailResponse)
def case_workflow(case_id: int, db: Session = Depends(get_db)) -> WorkflowDetailResponse:
    return WorkflowEngine().detail_for_case(db, case_id)
