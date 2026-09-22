"""Approval API — /api/v1/approvals."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.enums import ApprovalStatus, ApprovalType, CasePriority, RiskLevel
from app.schemas.approval import (
    ApprovalCreate,
    ApprovalDecision,
    ApprovalListResponse,
    ApprovalRead,
)
from app.schemas.audit import AuditRead
from app.services.approval import ApprovalService

router = APIRouter(prefix="/approvals", tags=["approvals"])


@router.post("", response_model=ApprovalRead, status_code=201)
def create_approval(payload: ApprovalCreate, db: Session = Depends(get_db)) -> ApprovalRead:
    return ApprovalService().create(db, payload)


@router.get("", response_model=ApprovalListResponse)
def list_approvals(
    db: Session = Depends(get_db),
    approval_type: ApprovalType | None = None,
    status: ApprovalStatus | None = None,
    risk_level: RiskLevel | None = None,
    priority: CasePriority | None = None,
    case_id: int | None = None,
    search: str | None = None,
    skip: int = 0,
    limit: int = Query(default=50, le=200),
) -> ApprovalListResponse:
    items, total = ApprovalService().list(
        db,
        skip=skip,
        limit=limit,
        approval_type=approval_type,
        status=status,
        risk_level=risk_level,
        priority=priority,
        case_id=case_id,
        search=search,
    )
    return ApprovalListResponse(items=items, total=total)


@router.get("/{approval_id}", response_model=ApprovalRead)
def get_approval(approval_id: int, db: Session = Depends(get_db)) -> ApprovalRead:
    return ApprovalService().get(db, approval_id)


@router.post("/{approval_id}/approve", response_model=ApprovalRead)
def approve_approval(
    approval_id: int, payload: ApprovalDecision, db: Session = Depends(get_db)
) -> ApprovalRead:
    return ApprovalService().approve(db, approval_id, payload)


@router.post("/{approval_id}/reject", response_model=ApprovalRead)
def reject_approval(
    approval_id: int, payload: ApprovalDecision, db: Session = Depends(get_db)
) -> ApprovalRead:
    return ApprovalService().reject(db, approval_id, payload)


@router.post("/{approval_id}/need-info", response_model=ApprovalRead)
def need_info_approval(
    approval_id: int, payload: ApprovalDecision, db: Session = Depends(get_db)
) -> ApprovalRead:
    return ApprovalService().need_info(db, approval_id, payload)


@router.get("/{approval_id}/history", response_model=list[AuditRead])
def approval_history(approval_id: int, db: Session = Depends(get_db)) -> list[AuditRead]:
    return ApprovalService().history(db, approval_id)
