"""LessonCandidate persistence — interface + SQLAlchemy implementation."""
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models.enums import (
    CaseType,
    DetectedProblemType,
    LessonStatus,
    RiskLevel,
    RootCauseCategory,
)
from app.models.lesson_candidate import LessonCandidate


class LessonCandidateRepository(ABC):
    @abstractmethod
    def create(self, db: Session, lesson: LessonCandidate) -> LessonCandidate: ...

    @abstractmethod
    def get(self, db: Session, lesson_id: int) -> LessonCandidate | None: ...

    @abstractmethod
    def get_by_number(self, db: Session, lesson_number: str) -> LessonCandidate | None: ...

    @abstractmethod
    def update(self, db: Session, lesson: LessonCandidate) -> LessonCandidate: ...

    @abstractmethod
    def list_for_case(self, db: Session, case_id: int) -> list[LessonCandidate]: ...

    @abstractmethod
    def list(
        self,
        db: Session,
        *,
        skip: int,
        limit: int,
        agent_id: int | None,
        platform: str | None,
        case_type: CaseType | None,
        problem_type: DetectedProblemType | None,
        root_cause: RootCauseCategory | None,
        risk_level: RiskLevel | None,
        status: LessonStatus | None,
        target_scope: str | None,
        search: str | None,
        case_id: int | None = None,
    ) -> tuple[list[LessonCandidate], int]: ...

    @abstractmethod
    def find_similar(
        self,
        db: Session,
        *,
        platform: str | None,
        case_type: CaseType | None,
        problem_type: DetectedProblemType | None,
        root_cause: RootCauseCategory | None,
        target_scope: str | None,
        exclude_id: int,
    ) -> list[LessonCandidate]: ...

    @abstractmethod
    def count_by_problem_type(self, db: Session, agent_id: int | None) -> dict[str, int]: ...


class SQLAlchemyLessonCandidateRepository(LessonCandidateRepository):
    def create(self, db: Session, lesson: LessonCandidate) -> LessonCandidate:
        lesson.lesson_number = f"TMP-{uuid4().hex[:8]}"
        db.add(lesson)
        db.flush()
        lesson.lesson_number = f"LSN-{datetime.now(timezone.utc).year}-{lesson.id:04d}"
        return lesson

    def get(self, db: Session, lesson_id: int) -> LessonCandidate | None:
        return db.scalar(
            select(LessonCandidate).where(
                LessonCandidate.id == lesson_id, LessonCandidate.deleted_at.is_(None)
            )
        )

    def get_by_number(self, db: Session, lesson_number: str) -> LessonCandidate | None:
        return db.scalar(
            select(LessonCandidate).where(
                LessonCandidate.lesson_number == lesson_number,
                LessonCandidate.deleted_at.is_(None),
            )
        )

    def update(self, db: Session, lesson: LessonCandidate) -> LessonCandidate:
        db.add(lesson)
        db.flush()
        return lesson

    def list_for_case(self, db: Session, case_id: int) -> list[LessonCandidate]:
        stmt = (
            select(LessonCandidate)
            .where(
                LessonCandidate.source_case_id == case_id,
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
        agent_id: int | None = None,
        platform: str | None = None,
        case_type: CaseType | None = None,
        problem_type: DetectedProblemType | None = None,
        root_cause: RootCauseCategory | None = None,
        risk_level: RiskLevel | None = None,
        status: LessonStatus | None = None,
        target_scope: str | None = None,
        search: str | None = None,
        case_id: int | None = None,
    ) -> tuple[list[LessonCandidate], int]:
        conditions = [LessonCandidate.deleted_at.is_(None)]
        if case_id is not None:
            conditions.append(LessonCandidate.source_case_id == case_id)
        if agent_id is not None:
            conditions.append(LessonCandidate.agent_id == agent_id)
        if platform:
            conditions.append(LessonCandidate.platform == platform)
        if case_type is not None:
            conditions.append(LessonCandidate.case_type == case_type)
        if problem_type is not None:
            conditions.append(LessonCandidate.detected_problem_type == problem_type)
        if root_cause is not None:
            conditions.append(LessonCandidate.root_cause_category == root_cause)
        if risk_level is not None:
            conditions.append(LessonCandidate.risk_level == risk_level)
        if status is not None:
            conditions.append(LessonCandidate.status == status)
        if target_scope:
            conditions.append(LessonCandidate.target_knowledge_scope == target_scope)
        if search:
            like = f"%{search}%"
            conditions.append(
                or_(
                    LessonCandidate.lesson_number.ilike(like),
                    LessonCandidate.title.ilike(like),
                    LessonCandidate.sop_code.ilike(like),
                )
            )

        total = db.scalar(select(func.count()).select_from(LessonCandidate).where(*conditions)) or 0
        stmt = (
            select(LessonCandidate)
            .where(*conditions)
            .order_by(LessonCandidate.id.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(db.scalars(stmt)), total

    def find_similar(
        self,
        db: Session,
        *,
        platform: str | None,
        case_type: CaseType | None,
        problem_type: DetectedProblemType | None,
        root_cause: RootCauseCategory | None,
        target_scope: str | None,
        exclude_id: int,
    ) -> list[LessonCandidate]:
        conditions = [LessonCandidate.deleted_at.is_(None), LessonCandidate.id != exclude_id]
        if problem_type is not None:
            conditions.append(LessonCandidate.detected_problem_type == problem_type)
        if root_cause is not None:
            conditions.append(LessonCandidate.root_cause_category == root_cause)
        if target_scope:
            conditions.append(LessonCandidate.target_knowledge_scope == target_scope)
        if platform:
            conditions.append(LessonCandidate.platform == platform)
        if case_type is not None:
            conditions.append(LessonCandidate.case_type == case_type)
        stmt = select(LessonCandidate).where(*conditions).order_by(LessonCandidate.id)
        return list(db.scalars(stmt))

    def count_by_problem_type(self, db: Session, agent_id: int | None) -> dict[str, int]:
        conditions = [LessonCandidate.deleted_at.is_(None)]
        if agent_id is not None:
            conditions.append(LessonCandidate.agent_id == agent_id)
        rows = db.execute(
            select(LessonCandidate.detected_problem_type, func.count())
            .where(*conditions)
            .group_by(LessonCandidate.detected_problem_type)
        ).all()
        return {pt.value: count for pt, count in rows if pt is not None}
