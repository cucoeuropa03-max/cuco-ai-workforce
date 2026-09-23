"""Autonomous Operations Center API — /api/v1/operations/*."""
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.enums import (
    CollaborationRequestStatus,
    CollaborationRequestType,
    OperationalGoalStatus,
    OperationalMemoryKind,
    OperationalPlanType,
    ReviewPeriod,
)
from app.services.autonomous_ops import (
    CollaborationService,
    CommandCenterService,
    ContractService,
    GoalService,
    ObservationService,
    OperationalMemoryService,
    PlanningService,
    QueueService,
    ReviewService,
    StrategyService,
)

router = APIRouter(prefix="/operations", tags=["operations"])


class GoalCreate(BaseModel):
    title: str = Field(min_length=1)
    goal_owner: str
    description: str | None = None
    supporting_agents: list[str] | None = None
    target_metrics: dict | None = None


class GoalStatusBody(BaseModel):
    status: OperationalGoalStatus


class MemoryBody(BaseModel):
    memory_kind: OperationalMemoryKind
    subject: str
    detail: str | None = None
    related_case_id: int | None = None


class CollaborationBody(BaseModel):
    requester_agent_code: str
    requester_agent_id: int | None = None
    target_agent_code: str
    request_type: CollaborationRequestType
    case_id: int | None = None
    summary: str
    payload: dict | None = None


class ResolveBody(BaseModel):
    status: CollaborationRequestStatus


class PlanBody(BaseModel):
    plan_type: OperationalPlanType
    subject: str
    content: dict | None = None
    related_case_id: int | None = None
    created_by_agent: str | None = None


class ReviewBody(BaseModel):
    period: ReviewPeriod = ReviewPeriod.DAILY


@router.get("/command-center")
def command_center(db: Session = Depends(get_db)) -> dict:
    return CommandCenterService().snapshot(db)


@router.get("/goals")
def list_goals(db: Session = Depends(get_db)) -> list[dict]:
    return [{"id": g.id, "goal_code": g.goal_code, "title": g.title, "goal_owner": g.goal_owner,
             "status": g.status.value, "target_metrics": g.target_metrics}
            for g in GoalService().list(db)]


@router.post("/goals")
def create_goal(body: GoalCreate, db: Session = Depends(get_db)) -> dict:
    goal = GoalService().create(db, title=body.title, goal_owner=body.goal_owner,
                                description=body.description, supporting_agents=body.supporting_agents,
                                target_metrics=body.target_metrics)
    return {"id": goal.id, "goal_code": goal.goal_code, "status": goal.status.value}


@router.post("/goals/{goal_id}/status")
def set_goal_status(goal_id: int, body: GoalStatusBody, db: Session = Depends(get_db)) -> dict:
    goal = GoalService().set_status(db, goal_id, body.status)
    return {"id": goal.id, "status": goal.status.value}


@router.get("/memory")
def list_memory(db: Session = Depends(get_db)) -> list[dict]:
    return [{"id": m.id, "memory_kind": m.memory_kind.value, "subject": m.subject, "detail": m.detail}
            for m in OperationalMemoryService().list(db)]


@router.post("/memory")
def record_memory(body: MemoryBody, db: Session = Depends(get_db)) -> dict:
    m = OperationalMemoryService().record(db, memory_kind=body.memory_kind, subject=body.subject,
                                          detail=body.detail, related_case_id=body.related_case_id)
    return {"id": m.id, "memory_kind": m.memory_kind.value}


@router.get("/contracts")
def list_contracts(db: Session = Depends(get_db)) -> list[dict]:
    return [{"agent_code": c.agent_code, "target_agent_code": c.target_agent_code,
             "allowed_interactions": c.allowed_interactions, "enabled": c.enabled}
            for c in ContractService().list(db)]


@router.get("/collaborations")
def list_collaborations(db: Session = Depends(get_db)) -> list[dict]:
    return [{"id": r.id, "request_code": r.request_code, "request_type": r.request_type.value,
             "target_agent_code": r.target_agent_code, "status": r.status.value, "summary": r.summary}
            for r in CollaborationService().list(db)]


@router.post("/collaborations")
def create_collaboration(body: CollaborationBody, db: Session = Depends(get_db)) -> dict:
    r = CollaborationService().request(
        db, requester_agent_code=body.requester_agent_code,
        requester_agent_id=body.requester_agent_id, target_agent_code=body.target_agent_code,
        request_type=body.request_type, case_id=body.case_id, summary=body.summary,
        payload=body.payload)
    return {"id": r.id, "request_code": r.request_code, "status": r.status.value}


@router.post("/collaborations/{request_id}/resolve")
def resolve_collaboration(request_id: int, body: ResolveBody, db: Session = Depends(get_db)) -> dict:
    r = CollaborationService().resolve(db, request_id, body.status)
    return {"id": r.id, "status": r.status.value}


@router.get("/plans")
def list_plans(db: Session = Depends(get_db)) -> list[dict]:
    return [{"id": p.id, "plan_type": p.plan_type.value, "subject": p.subject, "status": p.status}
            for p in PlanningService().list(db)]


@router.post("/plans")
def create_plan(body: PlanBody, db: Session = Depends(get_db)) -> dict:
    p = PlanningService().create(db, plan_type=body.plan_type, subject=body.subject,
                                 content=body.content, related_case_id=body.related_case_id,
                                 created_by_agent=body.created_by_agent)
    return {"id": p.id, "plan_type": p.plan_type.value}


@router.get("/queues")
def queues(db: Session = Depends(get_db)) -> dict:
    return QueueService().snapshot(db)


@router.get("/observation")
def observation(db: Session = Depends(get_db)) -> dict:
    return ObservationService().snapshot(db)


@router.get("/strategy")
def strategy(db: Session = Depends(get_db)) -> dict:
    return {"recommendations": StrategyService().recommendations(db)}


@router.post("/reviews")
def create_review(body: ReviewBody, db: Session = Depends(get_db)) -> dict:
    r = ReviewService().generate(db, body.period)
    return {"id": r.id, "review_period": r.review_period.value}


@router.get("/reviews")
def list_reviews(db: Session = Depends(get_db)) -> list[dict]:
    return [{"id": r.id, "review_period": r.review_period.value, "summary": r.summary,
             "findings": r.findings}
            for r in ReviewService().list(db)]
