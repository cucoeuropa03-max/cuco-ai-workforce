"""LessonCandidate — proposed lessons distilled from human modifications.

Candidates never update knowledge directly; they only exist for later review
and (in a future phase) conversion into a knowledge publication.
"""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.enums import LessonCandidateStatus
from app.models.lesson_candidate import LessonCandidate
from app.repositories.lesson_candidate import (
    LessonCandidateRepository,
    SQLAlchemyLessonCandidateRepository,
)
from app.services.errors import NotFoundError


class LessonCandidateService:
    def __init__(self, repository: LessonCandidateRepository | None = None) -> None:
        self._repo = repository or SQLAlchemyLessonCandidateRepository()

    def create(
        self,
        db: Session,
        *,
        case_id: int,
        recommendation_id: int | None,
        human_modification: str | None,
        proposed_change: str | None,
        target_scope_code: str | None,
        created_by: str | None,
    ) -> LessonCandidate:
        candidate = LessonCandidate(
            case_id=case_id,
            recommendation_id=recommendation_id,
            human_modification=human_modification,
            proposed_change=proposed_change,
            target_scope_code=target_scope_code,
            status=LessonCandidateStatus.PENDING,
            created_by=created_by,
        )
        return self._repo.create(db, candidate)

    def get(self, db: Session, candidate_id: int) -> LessonCandidate:
        candidate = self._repo.get(db, candidate_id)
        if candidate is None:
            raise NotFoundError("LessonCandidate", candidate_id)
        return candidate

    def list(
        self, db: Session, *, skip: int = 0, limit: int = 50, status: LessonCandidateStatus | None = None
    ) -> tuple[list[LessonCandidate], int]:
        return self._repo.list(db, skip=skip, limit=limit, status=status)

    def list_for_case(self, db: Session, case_id: int) -> list[LessonCandidate]:
        return self._repo.list_by_case(db, case_id)

    def set_status(
        self, db: Session, candidate_id: int, status: LessonCandidateStatus
    ) -> LessonCandidate:
        candidate = self.get(db, candidate_id)
        candidate.status = status
        return self._repo.update(db, candidate)
