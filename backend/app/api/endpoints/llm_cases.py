"""Case reasoning endpoints — /api/v1/cases/{case_id}/*.

Every business output produced here is a Recommendation that requires human
review; nothing is executed. Endpoints accept an idempotency key so repeated
requests map to the same request id.
"""
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.case import Case
from app.models.enums import CaseType
from app.repositories.case import SQLAlchemyCaseRepository
from app.services.agent_reasoning_service import AgentReasoningService
from app.services.errors import NotFoundError

router = APIRouter(tags=["llm-cases"])

_CASES = SQLAlchemyCaseRepository()


class ReasonRequest(BaseModel):
    agent_id: int | None = None
    task_type: str | None = None
    user_content: str | None = None
    idempotency_key: str | None = Field(default=None, max_length=100)


class RecommendationReviewRequest(BaseModel):
    decision: str  # APPROVED_UNCHANGED / APPROVED_WITH_EDIT / REJECTED
    human_modification: str | None = None
    decided_by: str = "human"


_TASK_BY_KIND: dict[str, dict[CaseType, str]] = {
    "classify": {
        CaseType.RETURN: "RETURN_CLASSIFICATION",
        CaseType.REFUND: "REFUND_CLASSIFICATION",
        CaseType.DISPUTE: "DISPUTE_CLASSIFICATION",
        CaseType.KNOWLEDGE: "CASE_CLASSIFICATION",
        CaseType.OTHER: "CASE_CLASSIFICATION",
    },
    "recommend": {
        CaseType.RETURN: "RETURN_RECOMMENDATION",
        CaseType.REFUND: "REFUND_RECOMMENDATION",
        CaseType.DISPUTE: "EVIDENCE_GAP_ANALYSIS",
        CaseType.KNOWLEDGE: "CASE_CLASSIFICATION",
        CaseType.OTHER: "CASE_CLASSIFICATION",
    },
    "reply": {
        CaseType.RETURN: "RETURN_REPLY_DRAFT",
        CaseType.REFUND: "REFUND_REPLY_DRAFT",
        CaseType.DISPUTE: "DISPUTE_RESPONSE_DRAFT",
        CaseType.KNOWLEDGE: "CASE_CLASSIFICATION",
        CaseType.OTHER: "CASE_CLASSIFICATION",
    },
}


def _case(db: Session, case_id: int) -> Case:
    case = _CASES.get(db, case_id)
    if case is None:
        raise NotFoundError("Case", case_id)
    return case


def _reason(db: Session, case_id: int, kind: str, body: ReasonRequest) -> dict:
    case = _case(db, case_id)
    task_type = body.task_type or _TASK_BY_KIND[kind].get(case.case_type, "CASE_CLASSIFICATION")
    result = AgentReasoningService().reason(
        db,
        case_id=case_id,
        task_type=task_type,
        agent_id=body.agent_id,
        user_content=body.user_content,
        idempotency_key=body.idempotency_key,
    )
    db.commit()
    return result.model_dump()


@router.post("/cases/{case_id}/analyze")
def analyze_case(case_id: int, body: ReasonRequest = ReasonRequest(),
                 db: Session = Depends(get_db)) -> dict:
    return _reason(db, case_id, "classify", body)


@router.post("/cases/{case_id}/generate-recommendation")
def generate_recommendation(case_id: int, body: ReasonRequest = ReasonRequest(),
                            db: Session = Depends(get_db)) -> dict:
    return _reason(db, case_id, "recommend", body)


@router.post("/cases/{case_id}/generate-reply-draft")
def generate_reply_draft(case_id: int, body: ReasonRequest = ReasonRequest(),
                         db: Session = Depends(get_db)) -> dict:
    return _reason(db, case_id, "reply", body)


@router.post("/cases/{case_id}/review-recommendation")
def review_recommendation(case_id: int, body: RecommendationReviewRequest,
                          db: Session = Depends(get_db)) -> dict:
    """Human review of the latest recommendation for a case."""
    from app.services.recommendation import RecommendationService

    _case(db, case_id)
    service = RecommendationService()
    rec = service.latest_for_case(db, case_id)
    if rec is None:
        raise NotFoundError("Recommendation", case_id)
    from app.models.enums import RecommendationStatus

    mapping = {
        "APPROVED_UNCHANGED": RecommendationStatus.ACCEPTED,
        "APPROVED_WITH_EDIT": RecommendationStatus.MODIFIED,
        "REJECTED": RecommendationStatus.REJECTED,
    }
    status = mapping.get(body.decision)
    if status is None:
        raise ValueError(f"invalid decision: {body.decision}")
    rec = service.decide(
        db, rec.id, status=status, decided_by=body.decided_by,
        human_modification=body.human_modification,
    )
    db.commit()
    return {"recommendation_id": rec.id, "status": rec.status.value}
