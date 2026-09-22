"""Lesson API — /api/v1/lessons (Phase 6 controlled learning)."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.enums import (
    CaseType,
    DetectedProblemType,
    LessonStatus,
    RiskLevel,
    RootCauseCategory,
)
from app.schemas.knowledge_change_proposal import (
    KnowledgeChangeProposalCreate,
    KnowledgeChangeProposalRead,
)
from app.schemas.lesson_candidate import (
    LessonGenerateRequest,
    LessonGenerateResponse,
    LessonListResponse,
    LessonRead,
)
from app.schemas.lesson_review import LessonMarkDuplicate, LessonReviewAction
from app.services.knowledge_change_proposal_service import KnowledgeChangeProposalService
from app.services.lesson_candidate import LessonCandidateService
from app.services.lesson_generation_service import LessonGenerationService
from app.services.lesson_review_service import LessonReviewService

router = APIRouter(prefix="/lessons", tags=["lessons"])


@router.post("/generate/{case_id}", response_model=LessonGenerateResponse)
def generate_lesson(
    case_id: int, payload: LessonGenerateRequest, db: Session = Depends(get_db)
) -> LessonGenerateResponse:
    outcome = LessonGenerationService().generate(db, case_id, payload)
    return LessonGenerateResponse(
        kind=outcome.kind,
        lesson=LessonRead.model_validate(outcome.lesson) if outcome.lesson else None,
        difference_summary=outcome.difference.difference_summary if outcome.difference else None,
        problem_type=outcome.difference.problem_type if outcome.difference else None,
    )


@router.get("", response_model=LessonListResponse)
def list_lessons(
    db: Session = Depends(get_db),
    case_id: int | None = None,
    agent_id: int | None = None,
    platform: str | None = None,
    case_type: CaseType | None = None,
    problem_type: DetectedProblemType | None = None,
    root_cause: RootCauseCategory | None = None,
    risk_level: RiskLevel | None = None,
    status: LessonStatus | None = None,
    target_scope: str | None = None,
    search: str | None = None,
    skip: int = 0,
    limit: int = Query(default=50, le=200),
) -> LessonListResponse:
    items, total = LessonCandidateService().list(
        db, skip=skip, limit=limit, case_id=case_id, agent_id=agent_id, platform=platform,
        case_type=case_type, problem_type=problem_type, root_cause=root_cause,
        risk_level=risk_level, status=status, target_scope=target_scope, search=search,
    )
    return LessonListResponse(items=items, total=total)


@router.get("/{lesson_id}", response_model=LessonRead)
def get_lesson(lesson_id: int, db: Session = Depends(get_db)) -> LessonRead:
    return LessonCandidateService().get(db, lesson_id)


@router.post("/{lesson_id}/triage", response_model=LessonRead)
def triage_lesson(
    lesson_id: int, payload: LessonReviewAction, db: Session = Depends(get_db)
) -> LessonRead:
    return LessonReviewService().triage(db, lesson_id, comment=payload.comment, owner=payload.owner)


@router.post("/{lesson_id}/request-information", response_model=LessonRead)
def request_information(
    lesson_id: int, payload: LessonReviewAction, db: Session = Depends(get_db)
) -> LessonRead:
    return LessonReviewService().request_information(db, lesson_id, comment=payload.comment)


@router.post("/{lesson_id}/mark-duplicate", response_model=LessonRead)
def mark_duplicate(
    lesson_id: int, payload: LessonMarkDuplicate, db: Session = Depends(get_db)
) -> LessonRead:
    return LessonReviewService().mark_duplicate(
        db, lesson_id, payload.duplicate_of_lesson_id,
        comment=payload.comment, actor_type=payload.actor_type,
    )


@router.post("/{lesson_id}/approve-for-proposal", response_model=LessonRead)
def approve_for_proposal(
    lesson_id: int, payload: LessonReviewAction, db: Session = Depends(get_db)
) -> LessonRead:
    return LessonReviewService().approve_for_proposal(
        db, lesson_id, comment=payload.comment, actor_type=payload.actor_type
    )


@router.post("/{lesson_id}/reject", response_model=LessonRead)
def reject_lesson(
    lesson_id: int, payload: LessonReviewAction, db: Session = Depends(get_db)
) -> LessonRead:
    return LessonReviewService().reject(
        db, lesson_id, comment=payload.comment, actor_type=payload.actor_type
    )


@router.post("/{lesson_id}/archive", response_model=LessonRead)
def archive_lesson(
    lesson_id: int, payload: LessonReviewAction, db: Session = Depends(get_db)
) -> LessonRead:
    return LessonReviewService().archive(db, lesson_id, comment=payload.comment)


@router.post("/{lesson_id}/create-proposal", response_model=KnowledgeChangeProposalRead, status_code=201)
def create_proposal_from_lesson(
    lesson_id: int, payload: KnowledgeChangeProposalCreate, db: Session = Depends(get_db)
) -> KnowledgeChangeProposalRead:
    payload.source_lesson_id = lesson_id
    return KnowledgeChangeProposalService().create(db, payload)
