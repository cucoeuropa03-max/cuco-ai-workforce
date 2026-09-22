"""Workflow API — /api/v1/workflows (Phase 5 Workflow Engine)."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.enums import SLALevel, WorkflowState
from app.schemas.evidence import EvidenceProvide, EvidenceRead
from app.schemas.recommendation import RecommendationDecision, RecommendationRead, RecommendationSubmit
from app.schemas.workflow import (
    WorkflowDecision,
    WorkflowDetailResponse,
    WorkflowEscalate,
    WorkflowKnowledgeReview,
    WorkflowListResponse,
    WorkflowRead,
    WorkflowStart,
    WorkflowTransition,
)
from app.services.workflow import WorkflowEngine

router = APIRouter(prefix="/workflows", tags=["workflows"])


@router.post("", response_model=WorkflowRead, status_code=201)
def start_workflow(payload: WorkflowStart, db: Session = Depends(get_db)) -> WorkflowRead:
    return WorkflowEngine().start(db, payload.case_id)


@router.get("", response_model=WorkflowListResponse)
def list_workflows(
    db: Session = Depends(get_db),
    state: WorkflowState | None = None,
    assigned_agent: str | None = None,
    sla_level: SLALevel | None = None,
    skip: int = 0,
    limit: int = Query(default=50, le=200),
) -> WorkflowListResponse:
    items, total = WorkflowEngine().list(
        db, skip=skip, limit=limit, state=state,
        assigned_agent=assigned_agent, sla_level=sla_level,
    )
    return WorkflowListResponse(items=items, total=total)


@router.get("/{workflow_id}", response_model=WorkflowDetailResponse)
def get_workflow(workflow_id: int, db: Session = Depends(get_db)) -> WorkflowDetailResponse:
    return WorkflowEngine().detail(db, workflow_id)


@router.post("/{workflow_id}/transition", response_model=WorkflowRead)
def transition_workflow(
    workflow_id: int, payload: WorkflowTransition, db: Session = Depends(get_db)
) -> WorkflowRead:
    return WorkflowEngine().transition(
        db, workflow_id, payload.to_state, actor=payload.actor, description=payload.description
    )


@router.post("/{workflow_id}/escalate", response_model=WorkflowRead)
def escalate_workflow(
    workflow_id: int, payload: WorkflowEscalate, db: Session = Depends(get_db)
) -> WorkflowRead:
    return WorkflowEngine().escalate(db, workflow_id, payload.reason, payload.actor)


@router.post("/{workflow_id}/evidence", response_model=EvidenceRead)
def provide_evidence(
    workflow_id: int, payload: EvidenceProvide, db: Session = Depends(get_db)
) -> EvidenceRead:
    return WorkflowEngine().provide_evidence(
        db, workflow_id, payload.name, provided_by=payload.provided_by, note=payload.note
    )


@router.post("/{workflow_id}/collect-evidence", response_model=WorkflowRead)
def collect_evidence(workflow_id: int, db: Session = Depends(get_db)) -> WorkflowRead:
    return WorkflowEngine().collect_evidence(db, workflow_id)


@router.post("/{workflow_id}/complete-evidence", response_model=WorkflowRead)
def complete_evidence(
    workflow_id: int, db: Session = Depends(get_db)
) -> WorkflowRead:
    return WorkflowEngine().complete_evidence(db, workflow_id)


@router.post("/{workflow_id}/knowledge-review", response_model=WorkflowRead)
def knowledge_review(
    workflow_id: int, payload: WorkflowKnowledgeReview, db: Session = Depends(get_db)
) -> WorkflowRead:
    return WorkflowEngine().review_knowledge(db, workflow_id, payload.query, payload.actor)


@router.post("/{workflow_id}/recommendation", response_model=WorkflowRead)
def submit_recommendation(
    workflow_id: int, payload: RecommendationSubmit, db: Session = Depends(get_db)
) -> WorkflowRead:
    return WorkflowEngine().submit_recommendation(
        db,
        workflow_id,
        recommendation=payload.recommendation,
        confidence=payload.confidence,
        risk_level=payload.risk_level,
        knowledge_refs=payload.knowledge_refs,
        actor=payload.actor,
    )


@router.post("/{workflow_id}/decision", response_model=WorkflowRead)
def workflow_decision(
    workflow_id: int, payload: WorkflowDecision, db: Session = Depends(get_db)
) -> WorkflowRead:
    return WorkflowEngine().decide(
        db, workflow_id, decision=payload.decision,
        actor_type=payload.actor_type, comment=payload.comment,
    )


@router.post("/{workflow_id}/decide-recommendation", response_model=RecommendationRead)
def decide_recommendation(
    workflow_id: int, payload: RecommendationDecision, db: Session = Depends(get_db)
) -> RecommendationRead:
    return WorkflowEngine().decide_recommendation(
        db,
        workflow_id,
        status=payload.status,
        decided_by=payload.decided_by,
        human_modification=payload.human_modification,
        target_scope_code=payload.target_scope_code,
        actor_type=payload.actor_type,
    )


@router.post("/{workflow_id}/execute", response_model=WorkflowRead)
def execute_workflow(workflow_id: int, db: Session = Depends(get_db)) -> WorkflowRead:
    return WorkflowEngine().execute(db, workflow_id)


@router.post("/{workflow_id}/resolve-lesson", response_model=WorkflowRead)
def resolve_lesson(workflow_id: int, db: Session = Depends(get_db)) -> WorkflowRead:
    return WorkflowEngine().resolve_lesson(db, workflow_id)


@router.post("/{workflow_id}/close", response_model=WorkflowRead)
def close_workflow(workflow_id: int, db: Session = Depends(get_db)) -> WorkflowRead:
    return WorkflowEngine().close(db, workflow_id)


@router.post("/{workflow_id}/refresh-sla", response_model=WorkflowRead)
def refresh_sla(workflow_id: int, db: Session = Depends(get_db)) -> WorkflowRead:
    return WorkflowEngine().refresh_sla(db, workflow_id)
