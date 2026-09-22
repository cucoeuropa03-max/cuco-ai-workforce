"""LessonCandidate — thin CRUD service over the lesson repository (Phase 6)."""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.enums import (
    CaseType,
    DetectedProblemType,
    LessonStatus,
    RiskLevel,
    RootCauseCategory,
)
from app.models.lesson_candidate import LessonCandidate
from app.repositories.lesson_candidate import (
    LessonCandidateRepository,
    SQLAlchemyLessonCandidateRepository,
)
from app.services.errors import NotFoundError


class LessonCandidateService:
    def __init__(self, repository: LessonCandidateRepository | None = None) -> None:
        self._repo = repository or SQLAlchemyLessonCandidateRepository()

    def create(self, db: Session, **fields) -> LessonCandidate:
        lesson = LessonCandidate(**fields)
        return self._repo.create(db, lesson)

    def get(self, db: Session, lesson_id: int) -> LessonCandidate:
        lesson = self._repo.get(db, lesson_id)
        if lesson is None:
            raise NotFoundError("LessonCandidate", lesson_id)
        return lesson

    def get_by_number(self, db: Session, lesson_number: str) -> LessonCandidate:
        lesson = self._repo.get_by_number(db, lesson_number)
        if lesson is None:
            raise NotFoundError("LessonCandidate", lesson_number)
        return lesson

    def list(self, db: Session, **filters) -> tuple[list[LessonCandidate], int]:
        return self._repo.list(db, **filters)

    def list_for_case(self, db: Session, case_id: int) -> list[LessonCandidate]:
        return self._repo.list_for_case(db, case_id)

    def find_similar(self, db: Session, **filters) -> list[LessonCandidate]:
        return self._repo.find_similar(db, **filters)

    def update(self, db: Session, lesson: LessonCandidate) -> LessonCandidate:
        return self._repo.update(db, lesson)

    def set_status(
        self, db: Session, lesson_id: int, status: LessonStatus, *, comment: str | None = None, owner: str | None = None
    ) -> LessonCandidate:
        lesson = self.get(db, lesson_id)
        lesson.status = status
        if comment:
            lesson.review_comment = comment
        if owner:
            lesson.review_owner = owner
        now = datetime.now(timezone.utc)
        if status == LessonStatus.UNDER_REVIEW:
            lesson.reviewed_at = now
        elif status == LessonStatus.APPROVED_FOR_KNOWLEDGE_PROPOSAL:
            lesson.approved_at = now
        elif status == LessonStatus.REJECTED:
            lesson.rejected_at = now
        elif status == LessonStatus.MERGED:
            lesson.merged_at = now
        return self._repo.update(db, lesson)

    def count_by_problem_type(self, db: Session, agent_id: int | None) -> dict[str, int]:
        return self._repo.count_by_problem_type(db, agent_id)
