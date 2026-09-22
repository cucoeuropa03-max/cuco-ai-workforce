"""Agent API — /api/v1/agents."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.enums import AgentStatus
from app.schemas.agent import (
    AgentCapabilitiesResponse,
    AgentStatusUpdate,
    AgentTimelineRead,
    EmployeeListResponse,
    EmployeeRead,
    KpiDefinitionRead,
    PermissionRead,
)
from app.schemas.knowledge import AgentKnowledgeScopeRead
from app.services.agent import AgentService
from app.services.knowledge_service import KnowledgeService

router = APIRouter(prefix="/agents", tags=["agents"])


@router.get("", response_model=EmployeeListResponse)
def list_agents(
    db: Session = Depends(get_db),
    status: AgentStatus | None = None,
    department: str | None = None,
    skip: int = 0,
    limit: int = Query(default=50, le=200),
) -> EmployeeListResponse:
    items, total = AgentService().list(
        db, status=status, department=department, skip=skip, limit=limit
    )
    return EmployeeListResponse(items=items, total=total)


@router.get("/{agent_id}", response_model=EmployeeRead)
def get_agent(agent_id: int, db: Session = Depends(get_db)) -> EmployeeRead:
    return AgentService().get(db, agent_id)


@router.get("/{agent_id}/permissions", response_model=list[PermissionRead])
def agent_permissions(agent_id: int, db: Session = Depends(get_db)) -> list[PermissionRead]:
    return AgentService().get_permissions(db, agent_id)


@router.get("/{agent_id}/capabilities", response_model=AgentCapabilitiesResponse)
def agent_capabilities(
    agent_id: int, db: Session = Depends(get_db)
) -> AgentCapabilitiesResponse:
    return AgentService().get_capabilities(db, agent_id)


@router.put("/{agent_id}/status", response_model=EmployeeRead)
def update_agent_status(
    agent_id: int, payload: AgentStatusUpdate, db: Session = Depends(get_db)
) -> EmployeeRead:
    return AgentService().update_status(db, agent_id, payload.status)


@router.get("/{agent_id}/timeline", response_model=list[AgentTimelineRead])
def agent_timeline(agent_id: int, db: Session = Depends(get_db)) -> list[AgentTimelineRead]:
    return AgentService().get_timeline(db, agent_id)


@router.get("/{agent_id}/kpis", response_model=list[KpiDefinitionRead])
def agent_kpis(agent_id: int, db: Session = Depends(get_db)) -> list[KpiDefinitionRead]:
    return AgentService().get_kpis(db, agent_id)


@router.get("/{agent_id}/knowledge-scopes", response_model=list[AgentKnowledgeScopeRead])
def agent_knowledge_scopes(
    agent_id: int, db: Session = Depends(get_db)
) -> list[AgentKnowledgeScopeRead]:
    return KnowledgeService().agent_scopes(db, agent_id)
