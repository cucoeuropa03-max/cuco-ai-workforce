"""Pydantic schemas for learning metrics."""
from pydantic import BaseModel


class LearningMetricsResponse(BaseModel):
    recommendation_review_count: int = 0
    human_acceptance_rate: float = 0.0
    human_edit_rate: float = 0.0
    rejection_rate: float = 0.0
    lesson_candidate_rate: float = 0.0
    recurring_error_count: int = 0
    knowledge_gap_count: int = 0
    missed_escalation_count: int = 0
    unauthorized_action_attempt_count: int = 0
    lesson_approval_rate: float = 0.0
    knowledge_proposal_count: int = 0
    knowledge_publication_success_rate: float = 0.0
    demo: bool = False


class LearningSummaryResponse(BaseModel):
    pending_lessons: int = 0
    under_review: int = 0
    need_information: int = 0
    duplicate_lessons: int = 0
    approved_for_proposal: int = 0
    proposals_pending_approval: int = 0
    publication_failures: int = 0
    recurring_errors: int = 0
    knowledge_gaps: int = 0
    missed_escalations: int = 0
    unauthorized_action_attempts: int = 0
    demo: bool = False
