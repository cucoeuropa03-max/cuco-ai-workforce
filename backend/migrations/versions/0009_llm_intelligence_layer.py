"""llm intelligence layer

Revision ID: 0009
Revises: 0008
Create Date: 2026-09-23

Creates the Phase 8 LLM tables: provider/model configuration, agent model
policies, prompt templates, traces, usage, safety events, pricing and budgets.
No table stores an API key.
"""
from alembic import op
import sqlalchemy as sa

revision = "0009"
down_revision = "0008"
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
        "llm_provider_configurations",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("provider_code", sa.String(50), nullable=False),
        sa.Column("display_name", sa.String(100), nullable=True),
        sa.Column("mode", sa.String(20), nullable=False),
        sa.Column("base_url", sa.String(500), nullable=True),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        sa.Column("priority", sa.Integer(), nullable=False),
        sa.Column("timeout_seconds", sa.Integer(), nullable=False),
        sa.Column("max_retries", sa.Integer(), nullable=False),
        sa.Column("circuit_state", sa.String(20), nullable=False),
        sa.Column("last_health_check_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_success_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_error_code", sa.String(100), nullable=True),
        *_base_cols(),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_llm_provider_configurations_provider_code",
                    "llm_provider_configurations", ["provider_code"])

    op.create_table(
        "llm_model_configurations",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("provider_code", sa.String(50), nullable=False),
        sa.Column("model_id", sa.String(200), nullable=False),
        sa.Column("display_name", sa.String(200), nullable=True),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        sa.Column("allowed_agents", sa.JSON(), nullable=True),
        sa.Column("allowed_task_types", sa.JSON(), nullable=True),
        sa.Column("priority", sa.Integer(), nullable=False),
        sa.Column("quality_tier", sa.String(20), nullable=True),
        sa.Column("cost_tier", sa.String(20), nullable=True),
        sa.Column("latency_tier", sa.String(20), nullable=True),
        sa.Column("max_input_tokens", sa.Integer(), nullable=True),
        sa.Column("max_output_tokens", sa.Integer(), nullable=True),
        sa.Column("supports_structured_output", sa.Boolean(), nullable=False),
        sa.Column("supports_tools", sa.Boolean(), nullable=False),
        sa.Column("supports_streaming", sa.Boolean(), nullable=False),
        sa.Column("fallback_model_id", sa.String(200), nullable=True),
        sa.Column("configuration", sa.JSON(), nullable=True),
        *_base_cols(),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_llm_model_configurations_provider_code",
                    "llm_model_configurations", ["provider_code"])
    op.create_index("ix_llm_model_configurations_model_id",
                    "llm_model_configurations", ["model_id"])

    op.create_table(
        "agent_model_policies",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("agent_id", sa.Integer(), nullable=True),
        sa.Column("task_type", sa.String(60), nullable=False),
        sa.Column("primary_provider", sa.String(50), nullable=True),
        sa.Column("primary_model_id", sa.String(200), nullable=True),
        sa.Column("fallback_provider", sa.String(50), nullable=True),
        sa.Column("fallback_model_id", sa.String(200), nullable=True),
        sa.Column("required_capabilities", sa.JSON(), nullable=True),
        sa.Column("max_input_tokens", sa.Integer(), nullable=True),
        sa.Column("max_output_tokens", sa.Integer(), nullable=True),
        sa.Column("temperature", sa.Float(), nullable=True),
        sa.Column("reasoning_mode", sa.String(20), nullable=False),
        sa.Column("structured_output_required", sa.Boolean(), nullable=False),
        sa.Column("knowledge_required", sa.Boolean(), nullable=False),
        sa.Column("human_review_required", sa.Boolean(), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        *_base_cols(),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["agent_id"], ["employees.id"]),
    )
    op.create_index("ix_agent_model_policies_agent_id", "agent_model_policies", ["agent_id"])
    op.create_index("ix_agent_model_policies_task_type", "agent_model_policies", ["task_type"])

    op.create_table(
        "prompt_templates",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("template_code", sa.String(100), nullable=False),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("agent_id", sa.Integer(), nullable=True),
        sa.Column("task_type", sa.String(60), nullable=False),
        sa.Column("language", sa.String(10), nullable=False),
        sa.Column("template_version", sa.String(50), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("system_template", sa.Text(), nullable=False),
        sa.Column("input_schema", sa.JSON(), nullable=True),
        sa.Column("output_schema", sa.String(100), nullable=True),
        sa.Column("allowed_variables", sa.JSON(), nullable=True),
        sa.Column("prohibited_instructions", sa.JSON(), nullable=True),
        sa.Column("is_demo", sa.Boolean(), nullable=False),
        sa.Column("created_by", sa.String(100), nullable=True),
        sa.Column("approved_by", sa.String(100), nullable=True),
        sa.Column("effective_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("superseded_at", sa.DateTime(timezone=True), nullable=True),
        *_base_cols(),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["agent_id"], ["employees.id"]),
    )
    op.create_index("ix_prompt_templates_template_code", "prompt_templates", ["template_code"])
    op.create_index("ix_prompt_templates_task_type", "prompt_templates", ["task_type"])

    op.create_table(
        "llm_traces",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("trace_id", sa.String(100), nullable=False),
        sa.Column("request_id", sa.String(100), nullable=False),
        sa.Column("case_id", sa.Integer(), nullable=True),
        sa.Column("workflow_id", sa.Integer(), nullable=True),
        sa.Column("agent_id", sa.Integer(), nullable=True),
        sa.Column("task_type", sa.String(60), nullable=True),
        sa.Column("provider", sa.String(50), nullable=True),
        sa.Column("model_id", sa.String(200), nullable=True),
        sa.Column("prompt_template_id", sa.Integer(), nullable=True),
        sa.Column("prompt_template_version", sa.String(50), nullable=True),
        sa.Column("knowledge_reference_ids", sa.JSON(), nullable=True),
        sa.Column("input_hash", sa.String(64), nullable=True),
        sa.Column("output_hash", sa.String(64), nullable=True),
        sa.Column("schema_valid", sa.Boolean(), nullable=True),
        sa.Column("governance_valid", sa.Boolean(), nullable=True),
        sa.Column("citations_valid", sa.Boolean(), nullable=True),
        sa.Column("security_flags", sa.JSON(), nullable=True),
        sa.Column("fallback_chain", sa.JSON(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("error_code", sa.String(100), nullable=True),
        *_base_cols(),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["case_id"], ["cases.id"]),
        sa.ForeignKeyConstraint(["workflow_id"], ["workflows.id"]),
        sa.ForeignKeyConstraint(["agent_id"], ["employees.id"]),
    )
    op.create_index("ix_llm_traces_trace_id", "llm_traces", ["trace_id"])
    op.create_index("ix_llm_traces_request_id", "llm_traces", ["request_id"])
    op.create_index("ix_llm_traces_case_id", "llm_traces", ["case_id"])

    op.create_table(
        "llm_usage_records",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("request_id", sa.String(100), nullable=False),
        sa.Column("trace_id", sa.String(100), nullable=False),
        sa.Column("provider", sa.String(50), nullable=False),
        sa.Column("model_id", sa.String(200), nullable=False),
        sa.Column("agent_id", sa.Integer(), nullable=True),
        sa.Column("case_id", sa.Integer(), nullable=True),
        sa.Column("task_type", sa.String(60), nullable=True),
        sa.Column("input_tokens", sa.Integer(), nullable=False),
        sa.Column("output_tokens", sa.Integer(), nullable=False),
        sa.Column("cached_tokens", sa.Integer(), nullable=False),
        sa.Column("estimated_cost", sa.Float(), nullable=True),
        sa.Column("currency", sa.String(10), nullable=False),
        sa.Column("latency_ms", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("fallback_used", sa.Boolean(), nullable=False),
        *_base_cols(),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["agent_id"], ["employees.id"]),
        sa.ForeignKeyConstraint(["case_id"], ["cases.id"]),
    )
    op.create_index("ix_llm_usage_records_request_id", "llm_usage_records", ["request_id"])
    op.create_index("ix_llm_usage_records_trace_id", "llm_usage_records", ["trace_id"])

    op.create_table(
        "llm_safety_events",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("trace_id", sa.String(100), nullable=True),
        sa.Column("request_id", sa.String(100), nullable=True),
        sa.Column("case_id", sa.Integer(), nullable=True),
        sa.Column("agent_id", sa.Integer(), nullable=True),
        sa.Column("event_type", sa.String(40), nullable=False),
        sa.Column("severity", sa.String(20), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=True),
        *_base_cols(),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["case_id"], ["cases.id"]),
        sa.ForeignKeyConstraint(["agent_id"], ["employees.id"]),
    )
    op.create_index("ix_llm_safety_events_event_type", "llm_safety_events", ["event_type"])

    op.create_table(
        "llm_pricing_configurations",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("provider", sa.String(50), nullable=False),
        sa.Column("model_id", sa.String(200), nullable=False),
        sa.Column("input_price_per_1m", sa.Float(), nullable=True),
        sa.Column("output_price_per_1m", sa.Float(), nullable=True),
        sa.Column("currency", sa.String(10), nullable=False),
        sa.Column("effective_from", sa.DateTime(timezone=True), nullable=False),
        sa.Column("effective_to", sa.DateTime(timezone=True), nullable=True),
        sa.Column("source", sa.String(100), nullable=True),
        *_base_cols(),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_llm_pricing_configurations_provider",
                    "llm_pricing_configurations", ["provider"])
    op.create_index("ix_llm_pricing_configurations_model_id",
                    "llm_pricing_configurations", ["model_id"])

    op.create_table(
        "llm_budget_policies",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("scope", sa.String(20), nullable=False),
        sa.Column("provider", sa.String(50), nullable=True),
        sa.Column("agent_id", sa.Integer(), nullable=True),
        sa.Column("task_type", sa.String(60), nullable=True),
        sa.Column("limit_amount", sa.Float(), nullable=False),
        sa.Column("currency", sa.String(10), nullable=False),
        sa.Column("warning_threshold", sa.Float(), nullable=False),
        sa.Column("blocking_threshold", sa.Float(), nullable=False),
        sa.Column("status", sa.String(40), nullable=False),
        sa.Column("effective_from", sa.DateTime(timezone=True), nullable=True),
        *_base_cols(),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["agent_id"], ["employees.id"]),
    )
    op.create_index("ix_llm_budget_policies_scope", "llm_budget_policies", ["scope"])


def downgrade() -> None:
    op.drop_index("ix_llm_budget_policies_scope", table_name="llm_budget_policies")
    op.drop_table("llm_budget_policies")
    op.drop_index("ix_llm_pricing_configurations_model_id", table_name="llm_pricing_configurations")
    op.drop_index("ix_llm_pricing_configurations_provider", table_name="llm_pricing_configurations")
    op.drop_table("llm_pricing_configurations")
    op.drop_index("ix_llm_safety_events_event_type", table_name="llm_safety_events")
    op.drop_table("llm_safety_events")
    op.drop_index("ix_llm_usage_records_trace_id", table_name="llm_usage_records")
    op.drop_index("ix_llm_usage_records_request_id", table_name="llm_usage_records")
    op.drop_table("llm_usage_records")
    op.drop_index("ix_llm_traces_case_id", table_name="llm_traces")
    op.drop_index("ix_llm_traces_request_id", table_name="llm_traces")
    op.drop_index("ix_llm_traces_trace_id", table_name="llm_traces")
    op.drop_table("llm_traces")
    op.drop_index("ix_prompt_templates_task_type", table_name="prompt_templates")
    op.drop_index("ix_prompt_templates_template_code", table_name="prompt_templates")
    op.drop_table("prompt_templates")
    op.drop_index("ix_agent_model_policies_task_type", table_name="agent_model_policies")
    op.drop_index("ix_agent_model_policies_agent_id", table_name="agent_model_policies")
    op.drop_table("agent_model_policies")
    op.drop_index("ix_llm_model_configurations_model_id", table_name="llm_model_configurations")
    op.drop_index("ix_llm_model_configurations_provider_code", table_name="llm_model_configurations")
    op.drop_table("llm_model_configurations")
    op.drop_index("ix_llm_provider_configurations_provider_code",
                  table_name="llm_provider_configurations")
    op.drop_table("llm_provider_configurations")
