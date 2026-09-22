"""LessonCandidate persistence — interface + SQLAlchemy implementation."""
from __future__ import annotations

from abc import ABC, abstractmethod

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.enums import LessonCandidateStatus
from app.models.lesson_candidate import LessonCandidate


class LessonCandidateRepository(ABC):
    @abstractmethod
    def create(self, db: Session, candidate: LessonCandidate) -> LessonCandidate: ...

    @abstractmethod
    def get(self, db: Session, candidate_id: int) -> LessonCandidate | None: ...

    @abstractmethod
    def list_by_case(self, db: Session, case_id: int) -> list[LessonCandidate]: ...

    @abstractmethod
    def list(
        self, db: Session, *, skip: int, limit: int, status: LessonCandidateStatus | None
    ) -> tuple[list[LessonCandidate], int]: ...

    @abstractmethod
    def update(self, db: Session, candidate: LessonCandidate) -> LessonCandidate: ...


class SQLAlchemyLessonCandidateRepository(LessonCandidateRepository):
    def create(self, db: Session, candidate: LessonCandidate) -> LessonCandidate:
        db.add(candidate)
        db.flush()
        return candidate

    def get(self, db: Session, candidate_id: int) -> LessonCandidate | None:
        return db.scalar(
            select(LessonCandidate).where(
                LessonCandidate.id == candidate_id, LessonCandidate.deleted_at.is_(None)
            )
        )

    def list_by_case(self, db: Session, case_id: int) -> list[LessonCandidate]:
        stmt = (
            select(LessonCandidate)
            .where(
                LessonCandidate.case_id == case_id,
                LessonCandidate.deleted_at.is_(None),
            )
            .order_by(LessonCandidate.id.desc())
        )
        return list(db.scalars(stmt))

    def list(
        self,
        db: Session,
        *,
        skip: int = 0,
        limit: int = 50,
        status: LessonCandidateStatus | None = None,
    ) -> tuple[list[LessonCandidate], int]:
        conditions = [LessonCandidate.deleted_at.is_(None)]
        if status is not None:
            conditions.append(LessonCandidate.status == status)
        total = (
            db.scalar(select(func.count()).select_from(LessonCandidate).where(*conditions))
            or 0
        )
        stmt = (
            select(LessonCandidate)
            .where(*conditions)
            .order_by(LessonCandidate.id.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(db.scalars(stmt)), total

    def update(self, db: Session, candidate: LessonCandidate) -> LessonCandidate:
        db.add(candidate)
        db.flush()
        return candidate
