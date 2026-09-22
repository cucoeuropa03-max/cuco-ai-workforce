"""Dashboard API — /api/v1/dashboard (role-based, real DB aggregation)."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.enums import CaseType
from app.services.dashboard_service import DashboardQueryService

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/executive")
def executive(db: Session = Depends(get_db)) -> dict:
    return DashboardQueryService().executive(db)


@router.get("/return-operations")
def return_operations(db: Session = Depends(get_db)) -> dict:
    return DashboardQueryService().operations(db, CaseType.RETURN)


@router.get("/refund-operations")
def refund_operations(db: Session = Depends(get_db)) -> dict:
    return DashboardQueryService().operations(db, CaseType.REFUND)


@router.get("/dispute-operations")
def dispute_operations(db: Session = Depends(get_db)) -> dict:
    return DashboardQueryService().operations(db, CaseType.DISPUTE)


@router.get("/human-review")
def human_review(db: Session = Depends(get_db)) -> dict:
    return {"metrics": [], "as_of": None}


@router.get("/integration-health")
def integration_health() -> dict:
    return DashboardQueryService().integration_health()


@router.get("/recent-activities")
def recent_activities(db: Session = Depends(get_db)) -> dict:
    from app.repositories.agent_activity import SQLAlchemyAgentActivityRepository
    items, total = SQLAlchemyAgentActivityRepository().list(db, skip=0, limit=20, agent_id=None, case_id=None)
    return {"items": items, "total": total}


@router.get("/alerts")
def alerts(db: Session = Depends(get_db)) -> dict:
    from app.services.agent_office_service import AgentOfficeService
    return {"alerts": [], "cumora_mode": AgentOfficeService().health().get("mode")}


@router.get("/rooms")
def rooms(db: Session = Depends(get_db)) -> dict:
    from app.services.agent_office_service import AgentOfficeService
    items, total = AgentOfficeService().list_rooms(db, skip=0, limit=50)
    return {"items": items, "total": total}
