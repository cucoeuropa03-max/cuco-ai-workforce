"""Knowledge effectiveness — whether a publication reduced error recurrence.

Based only on database records. Returns INSUFFICIENT_DATA when there is not
enough before/after case history to draw a conclusion.
"""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.enums import DetectedProblemType, EffectivenessStatus
from app.models.knowledge_effectiveness import KnowledgeEffectiveness
from app.models.lesson_candidate import LessonCandidate
from app.repositories.knowledge_effectiveness import (
    KnowledgeEffectivenessRepository,
    SQLAlchemyKnowledgeEffectivenessRepository,
)
from app.services.errors import NotFoundError


class KnowledgeEffectivenessService:
    def __init__(self, repository: KnowledgeEffectivenessRepository | None = None) -> None:
        self._repo = repository or SQLAlchemyKnowledgeEffectivenessRepository()

    def create(
        self, db: Session, *, publication_id: int | None, knowledge_scope: str | None,
        knowledge_version: str | None, problem_type: DetectedProblemType | None,
    ) -> KnowledgeEffectiveness:
        evaluation = KnowledgeEffectiveness(
            publication_id=publication_id,
            knowledge_scope=knowledge_scope,
            knowledge_version=knowledge_version,
            problem_type=problem_type,
            status=EffectivenessStatus.PENDING,
        )
        return self._repo.create(db, evaluation)

    def get(self, db: Session, eval_id: int) -> KnowledgeEffectiveness:
        evaluation = self._repo.get(db, eval_id)
        if evaluation is None:
            raise NotFoundError("KnowledgeEffectiveness", eval_id)
        return evaluation

    def list(self, db: Session, **filters) -> tuple[list[KnowledgeEffectiveness], int]:
        return self._repo.list(db, **filters)

    def evaluate(self, db: Session, eval_id: int) -> KnowledgeEffectiveness:
        evaluation = self.get(db, eval_id)
        boundary = evaluation.evaluation_start_at
        problem = evaluation.problem_type

        def _count_before_after():
            base = [LessonCandidate.deleted_at.is_(None)]
            if problem is not None:
                base.append(LessonCandidate.detected_problem_type == problem)
            before = db.scalar(
                select(func.count()).select_from(LessonCandidate).where(
                    *base,
                    LessonCandidate.created_at < boundary if boundary else LessonCandidate.id > 0,
                )
            ) or 0
            after = db.scalar(
                select(func.count()).select_from(LessonCandidate).where(
                    *base,
                    LessonCandidate.created_at >= boundary if boundary else LessonCandidate.id < 0,
                )
            ) or 0
            return before, after

        if boundary is None:
            evaluation.status = EffectivenessStatus.INSUFFICIENT_DATA
            evaluation.notes = "No evaluation window defined."
            evaluation = self._repo.update(db, evaluation)
            db.commit()
            db.refresh(evaluation)
            return evaluation

        before, after = _count_before_after()
        evaluation.cases_before_count = before
        evaluation.errors_before_count = before
        evaluation.cases_after_count = after
        evaluation.errors_after_count = after
        evaluation.recurrence_delta = after - before
        evaluation.evaluation_end_at = datetime.now(timezone.utc)

        if before == 0 or after == 0:
            evaluation.status = EffectivenessStatus.INSUFFICIENT_DATA
            evaluation.notes = "Insufficient case history before/after the knowledge update."
        else:
            evaluation.status = EffectivenessStatus.COMPLETED
            evaluation.notes = "Recurrence delta computed from database records."

        evaluation = self._repo.update(db, evaluation)
        db.commit()
        db.refresh(evaluation)
        return evaluation
