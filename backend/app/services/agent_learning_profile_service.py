"""Agent learning profile — objective counters recomputed from database events.

No subjective labels, no random numbers, no cross-agent ranking.
"""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.agent_learning_profile import AgentLearningProfile
from app.models.enums import DetectedProblemType, KnowledgeGapType, LessonStatus
from app.models.lesson_candidate import LessonCandidate
from app.models.positive_example import PositiveExample
from app.repositories.learning_profile import (
    LearningProfileRepository,
    SQLAlchemyLearningProfileRepository,
)


class AgentLearningProfileService:
    def __init__(self, repository: LearningProfileRepository | None = None) -> None:
        self._repo = repository or SQLAlchemyLearningProfileRepository()

    def get_or_create(self, db: Session, agent_id: int) -> AgentLearningProfile:
        profile = self._repo.get_by_agent(db, agent_id)
        if profile is None:
            profile = self._repo.upsert(db, AgentLearningProfile(agent_id=agent_id))
            db.commit()
            db.refresh(profile)
        return profile

    def recalculate(self, db: Session, agent_id: int) -> AgentLearningProfile:
        profile = self._repo.get_by_agent(db, agent_id) or AgentLearningProfile(agent_id=agent_id)

        def _lesson_count(*conditions):
            return db.scalar(
                select(func.count()).select_from(LessonCandidate).where(
                    LessonCandidate.deleted_at.is_(None),
                    LessonCandidate.agent_id == agent_id,
                    *conditions,
                )
            ) or 0

        profile.total_reviewed_recommendations = _lesson_count() + (
            db.scalar(
                select(func.count()).select_from(PositiveExample).where(
                    PositiveExample.deleted_at.is_(None), PositiveExample.agent_id == agent_id
                )
            ) or 0
        )
        profile.approved_unchanged_count = db.scalar(
            select(func.count()).select_from(PositiveExample).where(
                PositiveExample.deleted_at.is_(None), PositiveExample.agent_id == agent_id
            )
        ) or 0
        profile.approved_with_edit_count = _lesson_count(LessonCandidate.human_action == "APPROVED_WITH_EDIT")
        profile.rejected_count = _lesson_count(LessonCandidate.human_action == "REJECTED")
        profile.need_information_count = _lesson_count(LessonCandidate.human_action == "NEED_MORE_INFORMATION")
        profile.escalated_count = _lesson_count(LessonCandidate.human_action == "ESCALATED")
        profile.lesson_candidate_count = _lesson_count()
        profile.approved_lesson_count = _lesson_count(LessonCandidate.status.in_([LessonStatus.APPROVED_FOR_KNOWLEDGE_PROPOSAL, LessonStatus.MERGED]))
        profile.rejected_lesson_count = _lesson_count(LessonCandidate.status == LessonStatus.REJECTED)
        profile.missed_escalation_count = _lesson_count(LessonCandidate.detected_problem_type == DetectedProblemType.MISSED_ESCALATION)
        profile.unauthorized_action_attempt_count = _lesson_count(LessonCandidate.detected_problem_type == DetectedProblemType.UNAUTHORIZED_ACTION_ATTEMPT)
        profile.knowledge_gap_count = _lesson_count(
            LessonCandidate.knowledge_gap_type.isnot(None), LessonCandidate.knowledge_gap_type != KnowledgeGapType.NONE
        )
        profile.classification_error_count = _lesson_count(LessonCandidate.detected_problem_type.in_([DetectedProblemType.INTENT_CLASSIFICATION_ERROR, DetectedProblemType.WRONG_AGENT_ASSIGNMENT]))
        profile.sop_selection_error_count = _lesson_count(LessonCandidate.detected_problem_type == DetectedProblemType.WRONG_SOP_SELECTION)
        profile.risk_assessment_error_count = _lesson_count(LessonCandidate.detected_problem_type == DetectedProblemType.WRONG_RISK_LEVEL)
        profile.last_learning_activity_at = datetime.now(timezone.utc)

        profile = self._repo.upsert(db, profile)
        db.commit()
        db.refresh(profile)
        return profile

    def list(self, db: Session) -> list[AgentLearningProfile]:
        return self._repo.list(db)
