"""Audit API — /api/v1/audit."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.audit import AuditListResponse, AuditRead
from app.services.audit import AuditService
from app.services.errors import NotFoundError

router = APIRouter(prefix="/audit", tags=["audit"])


@router.get("", response_model=AuditListResponse)
def list_audit(
    db: Session = Depends(get_db),
    entity_type: str | None = None,
    entity_id: int | None = None,
    skip: int = 0,
    limit: int = Query(default=50, le=200),
) -> AuditListResponse:
    items, total = AuditService().list(
        db, entity_type=entity_type, entity_id=entity_id, skip=skip, limit=limit
    )
    return AuditListResponse(items=items, total=total)


@router.get("/{audit_id}", response_model=AuditRead)
def get_audit(audit_id: int, db: Session = Depends(get_db)) -> AuditRead:
    entry = AuditService().get(db, audit_id)
    if entry is None:
        raise NotFoundError("Audit", audit_id)
    return entry
