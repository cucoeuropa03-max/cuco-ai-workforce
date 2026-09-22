"""controlled learning system

Revision ID: 0007
Revises: 0006
Create Date: 2026-09-22

Rebuilds lesson_candidates with the full Phase 6 schema and adds
knowledge_change_proposals, agent_learning_profiles, positive_examples and
knowledge_effectiveness. Physical deletes remain forbidden at the application
layer; business models carry the soft-delete ``deleted_at`` column.
"""
from alembic import op
import sqlalchemy as sa

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None

_NOW = sa.text("CURRENT_TIMESTAMP")


def upgrade() -> None:
    # Rebuild lesson_candidates (Phase 5 -> Phase 6 schema).
    op.drop_table("lesson_candidates")
    op.create_table(
        "lesson_candidates",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("lesson_number", sa.String(50), nullable=False),
        sa.Column("source_case_id", sa.Integer(), nullable=False),
        sa.Column("source_workflow_id", sa.Integer(), nullable=True),
        sa.Column("source_recommendation_id", sa.Integer(), nullable=True),
        sa.Column("source_approval_id", sa.Integer(), nullable=True),
        sa.Column("agent_id", sa.Integer(), nullable=True),
        sa.Column("platform", sa.String(50), nullable=True),
        sa.Column("case_type", sa.String(30), nullable=True),
        sa.Column("sub_type", sa.String(100), nullable=True),
        sa.Column("sop_code", sa.String(100), nullable=True),
        sa.Column("title", sa.String(500), nullable=False),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("original_input_snapshot", sa.JSON(), nullable=True),
        sa.Column("original_ai_output", sa.Text(), nullable=True),
        sa.Column("human_final_output", sa.Text(), nullable=True),
        sa.Column("human_action", sa.String(40), nullable=True),
        sa.Column("human_feedback", sa.Text(), nullable=True),
        sa.Column("correction_reason", sa.Text(), nullable=True),
        sa.Column("difference_summary", sa.Text(), nullable=True),
        sa.Column("detected_problem_type", sa.String(50), nullable=True),
        sa.Column("root_cause_category", sa.String(50), nullable=True),
        sa.Column("knowledge_gap_type", sa.String(50), nullable=True),
        sa.Column("proposed_change_type", sa.String(50), nullable=True),
        sa.Column("proposed_change_summary", sa.Text(), nullable=True),
        sa.Column("proposed_content", sa.Text(), nullable=True),
        sa.Column("target_knowledge_scope", sa.String(100), nullable=True),
        sa.Column("target_knowledge_id", sa.String(200), nullable=True),
        sa.Column("target_knowledge_version", sa.String(100), nullable=True),
        sa.Column("evidence_references", sa.JSON(), nullable=True),
        sa.Column("knowledge_references", sa.JSON(), nullable=True),
        sa.Column("risk_level", sa.String(5), nullable=False),
        sa.Column("severity", sa.String(20), nullable=True),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("occurrence_count", sa.Integer(), nullable=False),
        sa.Column("duplicate_group_id", sa.String(50), nullable=True),
        sa.Column("status", sa.String(40), nullable=False),
        sa.Column("review_owner", sa.String(100), nullable=True),
        sa.Column("review_comment", sa.Text(), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("rejected_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("merged_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=_NOW, nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=_NOW, nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("lesson_number"),
        sa.ForeignKeyConstraint(["source_case_id"], ["cases.id"]),
        sa.ForeignKeyConstraint(["source_workflow_id"], ["workflows.id"]),
        sa.ForeignKeyConstraint(["source_recommendation_id"], ["recommendations.id"]),
        sa.ForeignKeyConstraint(["source_approval_id"], ["approvals.id"]),
        sa.ForeignKeyConstraint(["agent_id"], ["employees.id"]),
    )
    for col in ["source_case_id", "source_workflow_id", "source_recommendation_id",
                "source_approval_id", "agent_id", "detected_problem_type",
                "risk_level", "duplicate_group_id", "status"]:
        op.create_index(f"ix_lesson_candidates_{col}", "lesson_candidates", [col])

    op.create_table(
        "knowledge_change_proposals",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("proposal_number", sa.String(50), nullable=False),
        sa.Column("source_lesson_id", sa.Integer(), nullable=True),
        sa.Column("source_case_id", sa.Integer(), nullable=True),
        sa.Column("proposed_by_agent_id", sa.Integer(), nullable=True),
        sa.Column("proposal_type", sa.String(50), nullable=False),
        sa.Column("target_scope_code", sa.String(100), nullable=False),
        sa.Column("target_external_knowledge_id", sa.String(200), nullable=True),
        sa.Column("target_version", sa.String(100), nullable=True),
        sa.Column("title", sa.String(500), nullable=False),
        sa.Column("current_content_summary", sa.Text(), nullable=True),
        sa.Column("proposed_content", sa.Text(), nullable=True),
        sa.Column("change_summary", sa.Text(), nullable=True),
        sa.Column("business_reason", sa.Text(), nullable=True),
        sa.Column("evidence_references", sa.JSON(), nullable=True),
        sa.Column("affected_sop_codes", sa.JSON(), nullable=True),
        sa.Column("affected_platforms", sa.JSON(), nullable=True),
        sa.Column("risk_level", sa.String(5), nullable=False),
        sa.Column("status", sa.String(40), nullable=False),
        sa.Column("payload_hash", sa.String(64), nullable=True),
        sa.Column("approval_id", sa.Integer(), nullable=True),
        sa.Column("publication_id", sa.Integer(), nullable=True),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("rejected_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=_NOW, nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=_NOW, nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("proposal_number"),
        sa.ForeignKeyConstraint(["source_lesson_id"], ["lesson_candidates.id"]),
        sa.ForeignKeyConstraint(["source_case_id"], ["cases.id"]),
        sa.ForeignKeyConstraint(["proposed_by_agent_id"], ["employees.id"]),
        sa.ForeignKeyConstraint(["approval_id"], ["approvals.id"]),
        sa.ForeignKeyConstraint(["publication_id"], ["knowledge_publications.id"]),
    )
    op.create_index("ix_knowledge_change_proposals_source_lesson_id", "knowledge_change_proposals", ["source_lesson_id"])
    op.create_index("ix_knowledge_change_proposals_status", "knowledge_change_proposals", ["status"])
    op.create_index("ix_knowledge_change_proposals_approval_id", "knowledge_change_proposals", ["approval_id"])
    op.create_index("ix_knowledge_change_proposals_publication_id", "knowledge_change_proposals", ["publication_id"])

    op.create_table(
        "agent_learning_profiles",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("agent_id", sa.Integer(), nullable=False),
        sa.Column("total_reviewed_recommendations", sa.Integer(), nullable=False),
        sa.Column("approved_unchanged_count", sa.Integer(), nullable=False),
        sa.Column("approved_with_edit_count", sa.Integer(), nullable=False),
        sa.Column("rejected_count", sa.Integer(), nullable=False),
        sa.Column("need_information_count", sa.Integer(), nullable=False),
        sa.Column("escalated_count", sa.Integer(), nullable=False),
        sa.Column("lesson_candidate_count", sa.Integer(), nullable=False),
        sa.Column("approved_lesson_count", sa.Integer(), nullable=False),
        sa.Column("rejected_lesson_count", sa.Integer(), nullable=False),
        sa.Column("missed_escalation_count", sa.Integer(), nullable=False),
        sa.Column("unauthorized_action_attempt_count", sa.Integer(), nullable=False),
        sa.Column("knowledge_gap_count", sa.Integer(), nullable=False),
        sa.Column("classification_error_count", sa.Integer(), nullable=False),
        sa.Column("sop_selection_error_count", sa.Integer(), nullable=False),
        sa.Column("risk_assessment_error_count", sa.Integer(), nullable=False),
        sa.Column("last_learning_activity_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=_NOW, nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=_NOW, nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("agent_id"),
        sa.ForeignKeyConstraint(["agent_id"], ["employees.id"]),
    )

    op.create_table(
        "positive_examples",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("case_id", sa.Integer(), nullable=False),
        sa.Column("recommendation_id", sa.Integer(), nullable=True),
        sa.Column("agent_id", sa.Integer(), nullable=True),
        sa.Column("platform", sa.String(50), nullable=True),
        sa.Column("case_type", sa.String(30), nullable=True),
        sa.Column("sop_code", sa.String(100), nullable=True),
        sa.Column("knowledge_refs", sa.JSON(), nullable=True),
        sa.Column("risk_level", sa.String(5), nullable=False),
        sa.Column("approval_result", sa.String(50), nullable=True),
        sa.Column("final_case_result", sa.String(50), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=_NOW, nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=_NOW, nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["case_id"], ["cases.id"]),
        sa.ForeignKeyConstraint(["recommendation_id"], ["recommendations.id"]),
        sa.ForeignKeyConstraint(["agent_id"], ["employees.id"]),
    )
    op.create_index("ix_positive_examples_case_id", "positive_examples", ["case_id"])

    op.create_table(
        "knowledge_effectiveness",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("publication_id", sa.Integer(), nullable=True),
        sa.Column("knowledge_scope", sa.String(100), nullable=True),
        sa.Column("knowledge_version", sa.String(100), nullable=True),
        sa.Column("problem_type", sa.String(50), nullable=True),
        sa.Column("evaluation_start_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("evaluation_end_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("cases_before_count", sa.Integer(), nullable=False),
        sa.Column("errors_before_count", sa.Integer(), nullable=False),
        sa.Column("cases_after_count", sa.Integer(), nullable=False),
        sa.Column("errors_after_count", sa.Integer(), nullable=False),
        sa.Column("recurrence_delta", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=_NOW, nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=_NOW, nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["publication_id"], ["knowledge_publications.id"]),
    )
    op.create_index("ix_knowledge_effectiveness_publication_id", "knowledge_effectiveness", ["publication_id"])
    op.create_index("ix_knowledge_effectiveness_status", "knowledge_effectiveness", ["status"])


def downgrade() -> None:
    op.drop_index("ix_knowledge_effectiveness_status", table_name="knowledge_effectiveness")
    op.drop_index("ix_knowledge_effectiveness_publication_id", table_name="knowledge_effectiveness")
    op.drop_table("knowledge_effectiveness")
    op.drop_index("ix_positive_examples_case_id", table_name="positive_examples")
    op.drop_table("positive_examples")
    op.drop_table("agent_learning_profiles")
    op.drop_index("ix_knowledge_change_proposals_publication_id", table_name="knowledge_change_proposals")
    op.drop_index("ix_knowledge_change_proposals_approval_id", table_name="knowledge_change_proposals")
    op.drop_index("ix_knowledge_change_proposals_status", table_name="knowledge_change_proposals")
    op.drop_index("ix_knowledge_change_proposals_source_lesson_id", table_name="knowledge_change_proposals")
    op.drop_table("knowledge_change_proposals")
    for col in ["status", "duplicate_group_id", "risk_level", "detected_problem_type",
                "agent_id", "source_approval_id", "source_recommendation_id",
                "source_workflow_id", "source_case_id"]:
        op.drop_index(f"ix_lesson_candidates_{col}", table_name="lesson_candidates")
    op.drop_table("lesson_candidates")
    # Restore the Phase 5 lesson_candidates schema.
    op.create_table(
        "lesson_candidates",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("case_id", sa.Integer(), nullable=False),
        sa.Column("recommendation_id", sa.Integer(), nullable=True),
        sa.Column("human_modification", sa.Text(), nullable=True),
        sa.Column("proposed_change", sa.Text(), nullable=True),
        sa.Column("target_scope_code", sa.String(100), nullable=True),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("created_by", sa.String(100), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=_NOW, nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=_NOW, nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["case_id"], ["cases.id"]),
        sa.ForeignKeyConstraint(["recommendation_id"], ["recommendations.id"]),
    )
    op.create_index("ix_lesson_candidates_case_id", "lesson_candidates", ["case_id"])
    op.create_index("ix_lesson_candidates_recommendation_id", "lesson_candidates", ["recommendation_id"])
