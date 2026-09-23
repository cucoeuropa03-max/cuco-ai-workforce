"""autonomous operations center

Revision ID: 0014
Revises: 0013
Create Date: 2026-09-23

Creates the Phase 12 autonomous-operations tables (goals, memory, contracts,
collaboration requests, plans, reviews).
"""
from alembic import op
import sqlalchemy as sa

revision = "0014"
down_revision = "0013"
branch_labels = None
depends_on = None

_NOW = sa.text("CURRENT_TIMESTAMP")


def _base_cols():
    return [
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=_NOW, nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=_NOW, nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
    ]


def upgrade() -> None:
    op.create_table(
        "operational_goals",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("goal_code", sa.String(100), nullable=False),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("goal_owner", sa.String(100), nullable=True),
        sa.Column("supporting_agents", sa.JSON(), nullable=True),
        sa.Column("target_metrics", sa.JSON(), nullable=True),
        sa.Column("current_metrics", sa.JSON(), nullable=True),
        sa.Column("deadline", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("created_by_agent", sa.String(100), nullable=True),
        *_base_cols(),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("goal_code"),
    )
    op.create_index("ix_operational_goals_goal_code", "operational_goals", ["goal_code"])

    op.create_table(
        "operational_memories",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("memory_kind", sa.String(30), nullable=False),
        sa.Column("subject", sa.String(255), nullable=False),
        sa.Column("detail", sa.Text(), nullable=True),
        sa.Column("related_case_id", sa.Integer(), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        *_base_cols(),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["related_case_id"], ["cases.id"]),
    )
    op.create_index("ix_operational_memories_memory_kind", "operational_memories", ["memory_kind"])

    op.create_table(
        "agent_contracts",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("agent_code", sa.String(100), nullable=False),
        sa.Column("target_agent_code", sa.String(100), nullable=False),
        sa.Column("allowed_interactions", sa.JSON(), nullable=True),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        *_base_cols(),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_agent_contracts_agent_code", "agent_contracts", ["agent_code"])
    op.create_index("ix_agent_contracts_target_agent_code", "agent_contracts", ["target_agent_code"])

    op.create_table(
        "collaboration_requests",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("request_code", sa.String(100), nullable=False),
        sa.Column("requester_agent_id", sa.Integer(), nullable=True),
        sa.Column("target_agent_code", sa.String(100), nullable=False),
        sa.Column("request_type", sa.String(30), nullable=False),
        sa.Column("case_id", sa.Integer(), nullable=True),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=True),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        *_base_cols(),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("request_code"),
        sa.ForeignKeyConstraint(["requester_agent_id"], ["employees.id"]),
        sa.ForeignKeyConstraint(["case_id"], ["cases.id"]),
    )
    op.create_index("ix_collaboration_requests_request_code", "collaboration_requests", ["request_code"])
    op.create_index("ix_collaboration_requests_request_type", "collaboration_requests", ["request_type"])

    op.create_table(
        "operational_plans",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("plan_type", sa.String(30), nullable=False),
        sa.Column("subject", sa.String(255), nullable=False),
        sa.Column("content", sa.JSON(), nullable=True),
        sa.Column("related_case_id", sa.Integer(), nullable=True),
        sa.Column("created_by_agent", sa.String(100), nullable=True),
        sa.Column("status", sa.String(20), nullable=False),
        *_base_cols(),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["related_case_id"], ["cases.id"]),
    )
    op.create_index("ix_operational_plans_plan_type", "operational_plans", ["plan_type"])

    op.create_table(
        "operational_reviews",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("review_period", sa.String(10), nullable=False),
        sa.Column("period_start", sa.DateTime(timezone=True), nullable=True),
        sa.Column("period_end", sa.DateTime(timezone=True), nullable=True),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("findings", sa.JSON(), nullable=True),
        *_base_cols(),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_operational_reviews_review_period", "operational_reviews", ["review_period"])


def downgrade() -> None:
    op.drop_index("ix_operational_reviews_review_period", table_name="operational_reviews")
    op.drop_table("operational_reviews")
    op.drop_index("ix_operational_plans_plan_type", table_name="operational_plans")
    op.drop_table("operational_plans")
    op.drop_index("ix_collaboration_requests_request_type", table_name="collaboration_requests")
    op.drop_index("ix_collaboration_requests_request_code", table_name="collaboration_requests")
    op.drop_table("collaboration_requests")
    op.drop_index("ix_agent_contracts_target_agent_code", table_name="agent_contracts")
    op.drop_index("ix_agent_contracts_agent_code", table_name="agent_contracts")
    op.drop_table("agent_contracts")
    op.drop_index("ix_operational_memories_memory_kind", table_name="operational_memories")
    op.drop_table("operational_memories")
    op.drop_index("ix_operational_goals_goal_code", table_name="operational_goals")
    op.drop_table("operational_goals")
