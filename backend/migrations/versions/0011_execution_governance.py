"""execution governance layer

Revision ID: 0011
Revises: 0010
Create Date: 2026-09-23

Creates the Phase 10 execution-governance tables (action registry, requests,
plans, policy decisions, artifacts, verifications, tokens, browser sessions,
command records, replay, locks, domain policy). No secret (cookie/token/auth
state) is stored in any table.
"""
from alembic import op
import sqlalchemy as sa

revision = "0011"
down_revision = "0010"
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
        "execution_action_definitions",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("action_code", sa.String(100), nullable=False),
        sa.Column("display_name", sa.String(200), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("domain", sa.String(20), nullable=False),
        sa.Column("platform", sa.String(50), nullable=True),
        sa.Column("channel", sa.String(20), nullable=False),
        sa.Column("operation_type", sa.String(20), nullable=False),
        sa.Column("risk_level", sa.String(5), nullable=False),
        sa.Column("minimum_maturity_level", sa.String(40), nullable=False),
        sa.Column("required_agent_permissions", sa.JSON(), nullable=True),
        sa.Column("approval_required", sa.Boolean(), nullable=False),
        sa.Column("approval_type", sa.String(60), nullable=True),
        sa.Column("final_human_confirmation", sa.Boolean(), nullable=False),
        sa.Column("dry_run_required", sa.Boolean(), nullable=False),
        sa.Column("snapshot_required", sa.Boolean(), nullable=False),
        sa.Column("verification_required", sa.Boolean(), nullable=False),
        sa.Column("reversible", sa.Boolean(), nullable=False),
        sa.Column("compensating_action_code", sa.String(100), nullable=True),
        sa.Column("allowed_execution_modes", sa.JSON(), nullable=True),
        sa.Column("allowed_agents", sa.JSON(), nullable=True),
        sa.Column("input_schema", sa.JSON(), nullable=True),
        sa.Column("output_schema", sa.JSON(), nullable=True),
        sa.Column("prohibited_conditions", sa.JSON(), nullable=True),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        *_base_cols(),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("action_code"),
    )
    op.create_index("ix_execution_action_definitions_action_code",
                    "execution_action_definitions", ["action_code"])

    op.create_table(
        "execution_requests",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("execution_number", sa.String(50), nullable=False),
        sa.Column("case_id", sa.Integer(), nullable=True),
        sa.Column("workflow_id", sa.Integer(), nullable=True),
        sa.Column("task_id", sa.Integer(), nullable=True),
        sa.Column("approval_id", sa.Integer(), nullable=True),
        sa.Column("requested_by_agent_id", sa.Integer(), nullable=True),
        sa.Column("requested_by_human_id", sa.String(100), nullable=True),
        sa.Column("action_code", sa.String(100), nullable=False),
        sa.Column("platform", sa.String(50), nullable=True),
        sa.Column("execution_channel", sa.String(20), nullable=False),
        sa.Column("risk_level", sa.String(5), nullable=False),
        sa.Column("execution_mode", sa.String(20), nullable=False),
        sa.Column("maturity_level", sa.String(40), nullable=False),
        sa.Column("target_reference", sa.String(200), nullable=True),
        sa.Column("input_payload", sa.JSON(), nullable=True),
        sa.Column("input_hash", sa.String(64), nullable=True),
        sa.Column("policy_version", sa.String(50), nullable=True),
        sa.Column("action_version", sa.Integer(), nullable=True),
        sa.Column("status", sa.String(40), nullable=False),
        sa.Column("decision_reason", sa.Text(), nullable=True),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("executed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("failed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("expired_at", sa.DateTime(timezone=True), nullable=True),
        *_base_cols(),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("execution_number"),
        sa.ForeignKeyConstraint(["case_id"], ["cases.id"]),
        sa.ForeignKeyConstraint(["workflow_id"], ["workflows.id"]),
        sa.ForeignKeyConstraint(["task_id"], ["tasks.id"]),
        sa.ForeignKeyConstraint(["approval_id"], ["approvals.id"]),
        sa.ForeignKeyConstraint(["requested_by_agent_id"], ["employees.id"]),
    )
    op.create_index("ix_execution_requests_execution_number", "execution_requests", ["execution_number"])
    op.create_index("ix_execution_requests_action_code", "execution_requests", ["action_code"])
    op.create_index("ix_execution_requests_status", "execution_requests", ["status"])

    op.create_table(
        "execution_plans",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("execution_request_id", sa.Integer(), nullable=False),
        sa.Column("plan_number", sa.String(50), nullable=False),
        sa.Column("plan_version", sa.Integer(), nullable=False),
        sa.Column("action_code", sa.String(100), nullable=False),
        sa.Column("platform", sa.String(50), nullable=True),
        sa.Column("target_url_pattern", sa.String(500), nullable=True),
        sa.Column("preconditions", sa.JSON(), nullable=True),
        sa.Column("expected_page_identity", sa.JSON(), nullable=True),
        sa.Column("critical_fields", sa.JSON(), nullable=True),
        sa.Column("expected_effect", sa.Text(), nullable=True),
        sa.Column("potential_side_effects", sa.JSON(), nullable=True),
        sa.Column("rollback_plan", sa.JSON(), nullable=True),
        sa.Column("verification_plan", sa.JSON(), nullable=True),
        sa.Column("estimated_risk", sa.String(5), nullable=False),
        sa.Column("requires_human_observer", sa.Boolean(), nullable=False),
        sa.Column("final_human_step", sa.Boolean(), nullable=False),
        sa.Column("plan_hash", sa.String(64), nullable=False),
        sa.Column("created_by", sa.String(100), nullable=True),
        *_base_cols(),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["execution_request_id"], ["execution_requests.id"]),
    )
    op.create_index("ix_execution_plans_execution_request_id", "execution_plans", ["execution_request_id"])

    op.create_table(
        "execution_plan_steps",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("plan_id", sa.Integer(), nullable=False),
        sa.Column("step_number", sa.Integer(), nullable=False),
        sa.Column("step_type", sa.String(30), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("target_description", sa.Text(), nullable=True),
        sa.Column("allowed_command", sa.String(100), nullable=True),
        sa.Column("expected_before_state", sa.Text(), nullable=True),
        sa.Column("expected_after_state", sa.Text(), nullable=True),
        sa.Column("screenshot_before", sa.Boolean(), nullable=False),
        sa.Column("screenshot_after", sa.Boolean(), nullable=False),
        sa.Column("stop_conditions", sa.JSON(), nullable=True),
        sa.Column("verification_rule", sa.Text(), nullable=True),
        sa.Column("risk_level", sa.String(5), nullable=False),
        *_base_cols(),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["plan_id"], ["execution_plans.id"]),
    )
    op.create_index("ix_execution_plan_steps_plan_id", "execution_plan_steps", ["plan_id"])

    op.create_table(
        "execution_policy_decisions",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("execution_request_id", sa.Integer(), nullable=False),
        sa.Column("policy_version", sa.String(50), nullable=True),
        sa.Column("passed", sa.Boolean(), nullable=False),
        sa.Column("blocking_reasons", sa.JSON(), nullable=True),
        sa.Column("checks", sa.JSON(), nullable=True),
        sa.Column("summary", sa.Text(), nullable=True),
        *_base_cols(),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["execution_request_id"], ["execution_requests.id"]),
    )
    op.create_index("ix_execution_policy_decisions_execution_request_id",
                    "execution_policy_decisions", ["execution_request_id"])

    op.create_table(
        "execution_artifacts",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("execution_request_id", sa.Integer(), nullable=True),
        sa.Column("artifact_type", sa.String(30), nullable=False),
        sa.Column("reference", sa.String(500), nullable=False),
        sa.Column("content_hash", sa.String(64), nullable=True),
        sa.Column("mime_type", sa.String(100), nullable=True),
        sa.Column("source_url", sa.String(500), nullable=True),
        sa.Column("retention_days", sa.Integer(), nullable=False),
        sa.Column("redaction_applied", sa.Boolean(), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        *_base_cols(),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["execution_request_id"], ["execution_requests.id"]),
    )

    op.create_table(
        "execution_verifications",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("execution_request_id", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("signals", sa.JSON(), nullable=True),
        sa.Column("evidence", sa.Text(), nullable=True),
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("verified_by", sa.String(100), nullable=True),
        *_base_cols(),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["execution_request_id"], ["execution_requests.id"]),
    )
    op.create_index("ix_execution_verifications_execution_request_id",
                    "execution_verifications", ["execution_request_id"])

    op.create_table(
        "browser_sessions",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("session_code", sa.String(100), nullable=False),
        sa.Column("agent_id", sa.Integer(), nullable=True),
        sa.Column("platform", sa.String(50), nullable=True),
        sa.Column("case_id", sa.Integer(), nullable=True),
        sa.Column("execution_request_id", sa.Integer(), nullable=True),
        sa.Column("browser_engine", sa.String(50), nullable=False),
        sa.Column("profile_reference", sa.String(200), nullable=True),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("isolation_mode", sa.String(30), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_activity_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
        *_base_cols(),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("session_code"),
        sa.ForeignKeyConstraint(["agent_id"], ["employees.id"]),
        sa.ForeignKeyConstraint(["case_id"], ["cases.id"]),
        sa.ForeignKeyConstraint(["execution_request_id"], ["execution_requests.id"]),
    )
    op.create_index("ix_browser_sessions_session_code", "browser_sessions", ["session_code"])

    op.create_table(
        "browser_profile_references",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("profile_code", sa.String(100), nullable=False),
        sa.Column("platform", sa.String(50), nullable=True),
        sa.Column("storage_reference", sa.String(500), nullable=False),
        sa.Column("encryption_status", sa.String(20), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("allowed_agents", sa.JSON(), nullable=True),
        sa.Column("allowed_domains", sa.JSON(), nullable=True),
        sa.Column("last_verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        *_base_cols(),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("profile_code"),
    )
    op.create_index("ix_browser_profile_references_profile_code",
                    "browser_profile_references", ["profile_code"])

    op.create_table(
        "browser_command_records",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("execution_request_id", sa.Integer(), nullable=True),
        sa.Column("session_id", sa.Integer(), nullable=True),
        sa.Column("step_number", sa.Integer(), nullable=True),
        sa.Column("command_type", sa.String(50), nullable=False),
        sa.Column("sanitized_command", sa.String(500), nullable=False),
        sa.Column("target_description", sa.Text(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("exit_code", sa.Integer(), nullable=True),
        sa.Column("output_summary", sa.Text(), nullable=True),
        sa.Column("error_code", sa.String(100), nullable=True),
        sa.Column("before_artifact_id", sa.Integer(), nullable=True),
        sa.Column("after_artifact_id", sa.Integer(), nullable=True),
        sa.Column("verification_result", sa.String(30), nullable=True),
        *_base_cols(),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["execution_request_id"], ["execution_requests.id"]),
        sa.ForeignKeyConstraint(["session_id"], ["browser_sessions.id"]),
    )

    op.create_table(
        "execution_replay_records",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("execution_request_id", sa.Integer(), nullable=False),
        sa.Column("replay_code", sa.String(100), nullable=False),
        sa.Column("timeline", sa.JSON(), nullable=True),
        sa.Column("summary", sa.String(500), nullable=True),
        *_base_cols(),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["execution_request_id"], ["execution_requests.id"]),
    )

    op.create_table(
        "execution_locks",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("lock_key", sa.String(200), nullable=False),
        sa.Column("execution_request_id", sa.Integer(), nullable=True),
        sa.Column("locked_by", sa.String(100), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("released_at", sa.DateTime(timezone=True), nullable=True),
        *_base_cols(),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("lock_key"),
        sa.ForeignKeyConstraint(["execution_request_id"], ["execution_requests.id"]),
    )
    op.create_index("ix_execution_locks_lock_key", "execution_locks", ["lock_key"])

    op.create_table(
        "browser_domain_policies",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("domain", sa.String(200), nullable=False),
        sa.Column("allowed", sa.Boolean(), nullable=False),
        sa.Column("category", sa.String(30), nullable=False),
        sa.Column("note", sa.String(500), nullable=True),
        *_base_cols(),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("domain"),
    )
    op.create_index("ix_browser_domain_policies_domain", "browser_domain_policies", ["domain"])


def downgrade() -> None:
    for table in (
        "browser_domain_policies", "execution_locks", "execution_replay_records",
        "browser_command_records", "browser_profile_references", "browser_sessions",
        "execution_verifications", "execution_artifacts", "execution_policy_decisions",
        "execution_plan_steps", "execution_plans", "execution_requests",
        "execution_action_definitions",
    ):
        op.drop_table(table)
