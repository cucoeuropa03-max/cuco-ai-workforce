"""Execution Governance API — /api/v1/execution/* and /api/v1/browser/*."""
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.integrations.browser_agent.factory import get_browser_client
from app.models.enums import BrowserSessionStatus, ExecutionRequestStatus
from app.repositories.execution import (
    BrowserCommandRecordRepository,
    BrowserSessionRepository,
    ExecutionActionDefinitionRepository,
    ExecutionRequestRepository,
)
from app.services.execution_governance_service import ExecutionGovernanceService

router = APIRouter(tags=["execution"])

_SVC = ExecutionGovernanceService()


class CreateRequest(BaseModel):
    action_code: str
    case_id: int | None = None
    agent_id: int | None = None
    platform: str | None = None
    target_reference: str | None = None
    input_payload: dict | None = None


class AuthorizeBody(BaseModel):
    human_id: str | None = None


class ExecuteBody(BaseModel):
    token: str | None = None


class HumanConfirmBody(BaseModel):
    human_id: str = Field(min_length=1)


# ---- actions --------------------------------------------------------------

@router.get("/execution/actions")
def list_actions(db: Session = Depends(get_db)) -> list[dict]:
    return [
        {
            "id": a.id, "action_code": a.action_code, "display_name": a.display_name,
            "domain": a.domain.value, "channel": a.channel.value,
            "operation_type": a.operation_type.value, "risk_level": a.risk_level.value,
            "minimum_maturity_level": a.minimum_maturity_level.value,
            "approval_required": a.approval_required, "final_human_confirmation": a.final_human_confirmation,
            "enabled": a.enabled,
        }
        for a in ExecutionActionDefinitionRepository().list(db)
    ]


@router.get("/execution/actions/{action_code}")
def get_action(action_code: str, db: Session = Depends(get_db)) -> dict:
    a = ExecutionActionDefinitionRepository().get_by_code(db, action_code)
    if a is None:
        return {"detail": "action not found"}
    return {"action_code": a.action_code, "risk_level": a.risk_level.value,
            "approval_required": a.approval_required, "enabled": a.enabled}


# ---- requests -------------------------------------------------------------

@router.post("/execution/requests")
def create_request(body: CreateRequest, db: Session = Depends(get_db)) -> dict:
    request = _SVC.create_request(
        db, action_code=body.action_code, case_id=body.case_id, agent_id=body.agent_id,
        platform=body.platform, target_reference=body.target_reference,
        input_payload=body.input_payload,
    )
    return {"id": request.id, "execution_number": request.execution_number, "status": request.status.value}


@router.get("/execution/requests")
def list_requests(db: Session = Depends(get_db)) -> list[dict]:
    return [{"id": r.id, "execution_number": r.execution_number, "action_code": r.action_code,
             "status": r.status.value, "risk_level": r.risk_level.value}
            for r in ExecutionRequestRepository().list(db)]


@router.get("/execution/requests/{request_id}")
def get_request(request_id: int, db: Session = Depends(get_db)) -> dict:
    r = ExecutionRequestRepository().get(db, request_id)
    if r is None:
        return {"detail": "not found"}
    return {"id": r.id, "execution_number": r.execution_number, "action_code": r.action_code,
            "status": r.status.value, "risk_level": r.risk_level.value, "decision_reason": r.decision_reason}


@router.post("/execution/requests/{request_id}/evaluate")
def evaluate(request_id: int, db: Session = Depends(get_db)) -> dict:
    r = _SVC.evaluate(db, request_id)
    return {"id": r.id, "status": r.status.value, "risk_level": r.risk_level.value,
            "decision_reason": r.decision_reason}


@router.post("/execution/requests/{request_id}/generate-plan")
def generate_plan(request_id: int, db: Session = Depends(get_db)) -> dict:
    plan = _SVC.generate_plan(db, request_id)
    return {"id": plan.id, "plan_number": plan.plan_number, "plan_hash": plan.plan_hash,
            "steps": len(plan.steps)}


@router.post("/execution/requests/{request_id}/dry-run")
def dry_run(request_id: int, db: Session = Depends(get_db)) -> dict:
    return _SVC.dry_run(db, request_id)


@router.post("/execution/requests/{request_id}/submit-approval")
def submit_approval(request_id: int, db: Session = Depends(get_db)) -> dict:
    r = ExecutionRequestRepository().get(db, request_id)
    if r is not None:
        r.status = ExecutionRequestStatus.APPROVAL_PENDING
        ExecutionRequestRepository().update(db, r)
        db.commit()
    return {"id": request_id, "status": "APPROVAL_PENDING"}


@router.post("/execution/requests/{request_id}/authorize")
def authorize(request_id: int, body: AuthorizeBody, db: Session = Depends(get_db)) -> dict:
    return _SVC.authorize(db, request_id, body.human_id)


@router.post("/execution/requests/{request_id}/execute")
def execute(request_id: int, body: ExecuteBody, db: Session = Depends(get_db)) -> dict:
    r = _SVC.execute(db, request_id, body.token)
    return {"id": r.id, "status": r.status.value}


@router.post("/execution/requests/{request_id}/verify")
def verify(request_id: int, db: Session = Depends(get_db)) -> dict:
    r = _SVC.verify(db, request_id)
    return {"id": r.id, "status": r.status.value}


@router.post("/execution/requests/{request_id}/cancel")
def cancel(request_id: int, db: Session = Depends(get_db)) -> dict:
    r = _SVC.cancel(db, request_id)
    return {"id": r.id, "status": r.status.value}


@router.post("/execution/requests/{request_id}/human-confirm")
def human_confirm(request_id: int, body: HumanConfirmBody, db: Session = Depends(get_db)) -> dict:
    r = _SVC.human_confirm(db, request_id, body.human_id)
    return {"id": r.id, "status": r.status.value}


@router.get("/execution/requests/{request_id}/replay")
def replay(request_id: int, db: Session = Depends(get_db)) -> dict:
    commands = BrowserCommandRecordRepository().list_by_request(db, request_id)
    return {"request_id": request_id, "commands": [
        {"step_number": c.step_number, "command_type": c.command_type, "status": c.status,
         "output_summary": c.output_summary}
        for c in commands
    ]}


@router.get("/execution/dashboard")
def dashboard(db: Session = Depends(get_db)) -> dict:
    requests = ExecutionRequestRepository().list(db, limit=500)
    by_status: dict[str, int] = {}
    for r in requests:
        by_status[r.status.value] = by_status.get(r.status.value, 0) + 1
    return {"requests_total": len(requests), "by_status": by_status}


# ---- browser --------------------------------------------------------------

@router.get("/browser/health")
def browser_health() -> dict:
    return get_browser_client().health_check().model_dump()


@router.get("/browser/sessions")
def browser_sessions(db: Session = Depends(get_db)) -> list[dict]:
    return [{"id": s.id, "session_code": s.session_code, "status": s.status.value,
             "agent_id": s.agent_id, "case_id": s.case_id}
            for s in BrowserSessionRepository().list(db)]


@router.get("/browser/sessions/{session_id}")
def browser_session(session_id: int, db: Session = Depends(get_db)) -> dict:
    s = BrowserSessionRepository().get(db, session_id)
    if s is None:
        return {"detail": "not found"}
    return {"id": s.id, "session_code": s.session_code, "status": s.status.value}


@router.post("/browser/sessions/{session_id}/close")
def close_session(session_id: int, db: Session = Depends(get_db)) -> dict:
    s = BrowserSessionRepository().get(db, session_id)
    if s is not None:
        s.status = BrowserSessionStatus.CLOSED
        BrowserSessionRepository().update(db, s)
        db.commit()
    return {"id": session_id, "status": "CLOSED"}
