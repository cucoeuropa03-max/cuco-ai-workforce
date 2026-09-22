"""LessonCandidate API — /api/v1/lesson-candidates."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.enums import LessonCandidateStatus
from app.schemas.lesson_candidate import LessonCandidateListResponse, LessonCandidateRead
from app.services.lesson_candidate import LessonCandidateService

router = APIRouter(prefix="/lesson-candidates", tags=["lesson-candidates"])


@router.get("", response_model=LessonCandidateListResponse)
def list_candidates(
    db: Session = Depends(get_db),
    status: LessonCandidateStatus | None = None,
    skip: int = 0,
    limit: int = Query(default=50, le=200),
) -> LessonCandidateListResponse:
    items, total = LessonCandidateService().list(db, skip=skip, limit=limit, status=status)
    return LessonCandidateListResponse(items=items, total=total)


@router.post("/{candidate_id}/accept", response_model=LessonCandidateRead)
def accept_candidate(candidate_id: int, db: Session = Depends(get_db)) -> LessonCandidateRead:
    return LessonCandidateService().set_status(db, candidate_id, LessonCandidateStatus.ACCEPTED)


@router.post("/{candidate_id}/reject", response_model=LessonCandidateRead)
def reject_candidate(candidate_id: int, db: Session = Depends(get_db)) -> LessonCandidateRead:
    return LessonCandidateService().set_status(db, candidate_id, LessonCandidateStatus.REJECTED)
