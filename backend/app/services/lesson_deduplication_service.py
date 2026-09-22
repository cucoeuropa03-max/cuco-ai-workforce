"""Lesson de-duplication — rule-based (no vector/LLM clustering)."""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.learning_rules import LearningRules
from app.models.enums import LessonStatus, RiskLevel
from app.models.lesson_candidate import LessonCandidate
from app.services.audit import AuditService
from app.services.errors import GovernanceViolationException, NotFoundError
from app.services.lesson_candidate import LessonCandidateService


class LessonDeduplicationService:
    def __init__(
        self,
        lesson_service: LessonCandidateService | None = None,
        audit_service: AuditService | None = None,
        rules: LearningRules | None = None,
    ) -> None:
        self._lessons = lesson_service or LessonCandidateService()
        self._audit = audit_service or AuditService()
        self._rules = rules or LearningRules()

    def find_candidates(self, db: Session, lesson_id: int) -> list[LessonCandidate]:
        lesson = self._lessons.get(db, lesson_id)
        return self._lessons.find_similar(
            db,
            platform=lesson.platform,
            case_type=lesson.case_type,
            problem_type=lesson.detected_problem_type,
            root_cause=lesson.root_cause_category,
            target_scope=lesson.target_knowledge_scope,
            exclude_id=lesson.id,
        )

    def classify(self, db: Session, lesson_id: int) -> str | None:
        """Return 'exact', 'possible', 'recurring' or None."""
        lesson = self._lessons.get(db, lesson_id)
        candidates = self.find_candidates(db, lesson_id)
        if not candidates:
            return None
        for other in candidates:
            if (
                other.platform == lesson.platform
                and other.case_type == lesson.case_type
                and other.detected_problem_type == lesson.detected_problem_type
                and other.root_cause_category == lesson.root_cause_category
                and other.target_knowledge_scope == lesson.target_knowledge_scope
            ):
                return "exact"
        for other in candidates:
            if other.detected_problem_type == lesson.detected_problem_type and other.root_cause_category == lesson.root_cause_category:
                return "possible"
        return "recurring"

    def mark_duplicate(
        self, db: Session, lesson_id: int, duplicate_of_id: int, *, comment: str | None = None, actor_type: str = "human"
    ) -> LessonCandidate:
        lesson = self._lessons.get(db, lesson_id)
        master = self._lessons.get(db, duplicate_of_id)
        if lesson.id == master.id:
            raise GovernanceViolationException("duplicate_self")

        # L4/L5 must never be auto-merged; a human must confirm.
        high_risk = lesson.risk_level in (RiskLevel.L4, RiskLevel.L5) or master.risk_level in (RiskLevel.L4, RiskLevel.L5)
        if high_risk and actor_type != "human":
            raise GovernanceViolationException("merge_high_risk_lesson")

        lesson.status = LessonStatus.DUPLICATE
        lesson.duplicate_group_id = master.lesson_number
        lesson.review_comment = comment
        master.occurrence_count = (master.occurrence_count or 0) + 1
        self._lessons.update(db, lesson)
        self._lessons.update(db, master)
        self._audit.record(
            db, entity_type="lesson_candidate", entity_id=lesson.id,
            action="LESSON_MARKED_DUPLICATE",
            before={"status": LessonStatus.PROPOSED.value},
            after={"status": LessonStatus.DUPLICATE.value, "duplicate_of": master.lesson_number},
        )
        db.commit()
        db.refresh(lesson)
        return lesson
