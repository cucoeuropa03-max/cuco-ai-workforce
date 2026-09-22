"""Learning metrics — every number is computed from database records (never
randomized, never a fixed fake)."""
from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.enums import (
    DetectedProblemType,
    KnowledgeGapType,
    KnowledgeProposalStatus,
    LessonStatus,
)
from app.models.knowledge_change_proposal import KnowledgeChangeProposal
from app.models.lesson_candidate import LessonCandidate
from app.models.positive_example import PositiveExample
from app.schemas.learning_metrics import LearningMetricsResponse, LearningSummaryResponse


def _count(db: Session, model, *conditions) -> int:
    return db.scalar(select(func.count()).select_from(model).where(*conditions)) or 0


class LearningMetricsService:
    def summary(self, db: Session) -> LearningSummaryResponse:
        return LearningSummaryResponse(
            pending_lessons=_count(db, LessonCandidate, LessonCandidate.deleted_at.is_(None), LessonCandidate.status == LessonStatus.PROPOSED),
            under_review=_count(db, LessonCandidate, LessonCandidate.deleted_at.is_(None), LessonCandidate.status == LessonStatus.UNDER_REVIEW),
            need_information=_count(db, LessonCandidate, LessonCandidate.deleted_at.is_(None), LessonCandidate.status == LessonStatus.NEED_INFORMATION),
            duplicate_lessons=_count(db, LessonCandidate, LessonCandidate.deleted_at.is_(None), LessonCandidate.status == LessonStatus.DUPLICATE),
            approved_for_proposal=_count(db, LessonCandidate, LessonCandidate.deleted_at.is_(None), LessonCandidate.status == LessonStatus.APPROVED_FOR_KNOWLEDGE_PROPOSAL),
            proposals_pending_approval=_count(db, KnowledgeChangeProposal, KnowledgeChangeProposal.deleted_at.is_(None), KnowledgeChangeProposal.status == KnowledgeProposalStatus.APPROVAL_PENDING),
            publication_failures=_count(db, KnowledgeChangeProposal, KnowledgeChangeProposal.deleted_at.is_(None), KnowledgeChangeProposal.status == KnowledgeProposalStatus.PUBLICATION_FAILED),
            recurring_errors=_count(db, LessonCandidate, LessonCandidate.deleted_at.is_(None), LessonCandidate.occurrence_count > 1),
            knowledge_gaps=_count(db, LessonCandidate, LessonCandidate.deleted_at.is_(None), LessonCandidate.knowledge_gap_type.isnot(None), LessonCandidate.knowledge_gap_type != KnowledgeGapType.NONE),
            missed_escalations=_count(db, LessonCandidate, LessonCandidate.deleted_at.is_(None), LessonCandidate.detected_problem_type == DetectedProblemType.MISSED_ESCALATION),
            unauthorized_action_attempts=_count(db, LessonCandidate, LessonCandidate.deleted_at.is_(None), LessonCandidate.detected_problem_type == DetectedProblemType.UNAUTHORIZED_ACTION_ATTEMPT),
            demo=True,
        )

    def metrics(self, db: Session) -> LearningMetricsResponse:
        total_lessons = _count(db, LessonCandidate, LessonCandidate.deleted_at.is_(None))
        positive = _count(db, PositiveExample, PositiveExample.deleted_at.is_(None))
        reviewed = total_lessons + positive

        approved_unchanged = positive
        approved_with_edit = _count(db, LessonCandidate, LessonCandidate.deleted_at.is_(None), LessonCandidate.human_action == "APPROVED_WITH_EDIT")
        rejected = _count(db, LessonCandidate, LessonCandidate.deleted_at.is_(None), LessonCandidate.human_action == "REJECTED")

        approved_lessons = _count(db, LessonCandidate, LessonCandidate.deleted_at.is_(None), LessonCandidate.status == LessonStatus.APPROVED_FOR_KNOWLEDGE_PROPOSAL)
        proposals = _count(db, KnowledgeChangeProposal, KnowledgeChangeProposal.deleted_at.is_(None))
        published = _count(db, KnowledgeChangeProposal, KnowledgeChangeProposal.deleted_at.is_(None), KnowledgeChangeProposal.status == KnowledgeProposalStatus.PUBLISHED)
        pub_failed = _count(db, KnowledgeChangeProposal, KnowledgeChangeProposal.deleted_at.is_(None), KnowledgeChangeProposal.status == KnowledgeProposalStatus.PUBLICATION_FAILED)

        def _rate(num: int, den: int) -> float:
            return round(num / den, 4) if den else 0.0

        return LearningMetricsResponse(
            recommendation_review_count=reviewed,
            human_acceptance_rate=_rate(approved_unchanged, reviewed),
            human_edit_rate=_rate(approved_with_edit, reviewed),
            rejection_rate=_rate(rejected, reviewed),
            lesson_candidate_rate=_rate(total_lessons, reviewed),
            recurring_error_count=_count(db, LessonCandidate, LessonCandidate.deleted_at.is_(None), LessonCandidate.occurrence_count > 1),
            knowledge_gap_count=_count(db, LessonCandidate, LessonCandidate.deleted_at.is_(None), LessonCandidate.knowledge_gap_type.isnot(None), LessonCandidate.knowledge_gap_type != KnowledgeGapType.NONE),
            missed_escalation_count=_count(db, LessonCandidate, LessonCandidate.deleted_at.is_(None), LessonCandidate.detected_problem_type == DetectedProblemType.MISSED_ESCALATION),
            unauthorized_action_attempt_count=_count(db, LessonCandidate, LessonCandidate.deleted_at.is_(None), LessonCandidate.detected_problem_type == DetectedProblemType.UNAUTHORIZED_ACTION_ATTEMPT),
            lesson_approval_rate=_rate(approved_lessons, total_lessons),
            knowledge_proposal_count=proposals,
            knowledge_publication_success_rate=_rate(published, published + pub_failed),
            demo=True,
        )
