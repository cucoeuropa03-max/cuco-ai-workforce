"""Pydantic schema for AgentLearningProfile."""
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class AgentLearningProfileRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    agent_id: int
    total_reviewed_recommendations: int
    approved_unchanged_count: int
    approved_with_edit_count: int
    rejected_count: int
    need_information_count: int
    escalated_count: int
    lesson_candidate_count: int
    approved_lesson_count: int
    rejected_lesson_count: int
    missed_escalation_count: int
    unauthorized_action_attempt_count: int
    knowledge_gap_count: int
    classification_error_count: int
    sop_selection_error_count: int
    risk_assessment_error_count: int
    last_learning_activity_at: datetime | None
    created_at: datetime
    updated_at: datetime
