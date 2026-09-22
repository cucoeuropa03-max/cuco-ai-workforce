"""Lesson review — the LessonStatus state machine + human-gated actions."""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.enums import LessonStatus, RiskLevel
from app.models.lesson_candidate import LessonCandidate
from app.services.audit import AuditService
from app.services.errors import GovernanceViolationException, InvalidTransitionError
from app.services.lesson_candidate import LessonCandidateService
from app.services.lesson_deduplication_service import LessonDeduplicationService


class LessonReviewService:
    def __init__(
        self,
        lesson_service: LessonCandidateService | None = None,
        dedup_service: LessonDeduplicationService | None = None,
        audit_service: AuditService | None = None,
    ) -> None:
        self._lessons = lesson_service or LessonCandidateService()
        self._dedup = dedup_service or LessonDeduplicationService()
        self._audit = audit_service or AuditService()

    def triage(self, db: Session, lesson_id: int, *, comment: str | None = None, owner: str | None = None) -> LessonCandidate:
        return self._move(db, lesson_id, LessonStatus.TRIAGED, "LESSON_TRIAGED", comment, owner,
                          allowed_from={LessonStatus.PROPOSED})

    def start_review(self, db: Session, lesson_id: int, *, owner: str | None = None) -> LessonCandidate:
        return self._move(db, lesson_id, LessonStatus.UNDER_REVIEW, "LESSON_REVIEW_STARTED", None, owner,
                          allowed_from={LessonStatus.PROPOSED, LessonStatus.TRIAGED})

    def request_information(self, db: Session, lesson_id: int, *, comment: str | None = None) -> LessonCandidate:
        return self._move(db, lesson_id, LessonStatus.NEED_INFORMATION, "LESSON_INFORMATION_REQUESTED", comment, None,
                          allowed_from={LessonStatus.PROPOSED, LessonStatus.TRIAGED, LessonStatus.UNDER_REVIEW})

    def approve_for_proposal(self, db: Session, lesson_id: int, *, comment: str | None = None, actor_type: str = "human") -> LessonCandidate:
        if actor_type != "human":
            raise GovernanceViolationException("approve_lesson")
        lesson = self._lessons.get(db, lesson_id)
        self._require_human_for_high_risk(lesson, actor_type)
        return self._move(db, lesson_id, LessonStatus.APPROVED_FOR_KNOWLEDGE_PROPOSAL,
                          "LESSON_APPROVED_FOR_PROPOSAL", comment, None,
                          allowed_from={LessonStatus.UNDER_REVIEW, LessonStatus.TRIAGED})

    def reject(self, db: Session, lesson_id: int, *, comment: str | None = None, actor_type: str = "human") -> LessonCandidate:
        if actor_type != "human":
            raise GovernanceViolationException("reject_lesson")
        return self._move(db, lesson_id, LessonStatus.REJECTED, "LESSON_REJECTED", comment, None,
                          allowed_from={LessonStatus.UNDER_REVIEW, LessonStatus.TRIAGED, LessonStatus.PROPOSED})

    def archive(self, db: Session, lesson_id: int, *, comment: str | None = None) -> LessonCandidate:
        return self._move(db, lesson_id, LessonStatus.ARCHIVED, "LESSON_ARCHIVED", comment, None,
                          allowed_from={s for s in LessonStatus if s not in (LessonStatus.ARCHIVED,)})

    def mark_duplicate(self, db: Session, lesson_id: int, duplicate_of_id: int, *, comment: str | None = None, actor_type: str = "human") -> LessonCandidate:
        return self._dedup.mark_duplicate(db, lesson_id, duplicate_of_id, comment=comment, actor_type=actor_type)

    # ---- internals -------------------------------------------------------

    def _require_human_for_high_risk(self, lesson: LessonCandidate, actor_type: str) -> None:
        if lesson.risk_level in (RiskLevel.L4, RiskLevel.L5) and actor_type != "human":
            raise GovernanceViolationException("high_risk_lesson_review")

    def _move(
        self, db: Session, lesson_id: int, target: LessonStatus, event: str,
        comment: str | None, owner: str | None, allowed_from: set[LessonStatus],
    ) -> LessonCandidate:
        lesson = self._lessons.get(db, lesson_id)
        if lesson.status not in allowed_from:
            raise InvalidTransitionError(lesson.status.value, target.value)
        before = lesson.status.value
        lesson = self._lessons.set_status(db, lesson_id, target, comment=comment, owner=owner)
        self._audit.record(
            db, entity_type="lesson_candidate", entity_id=lesson.id, action=event,
            before={"status": before}, after={"status": target.value},
        )
        db.commit()
        db.refresh(lesson)
        return lesson
