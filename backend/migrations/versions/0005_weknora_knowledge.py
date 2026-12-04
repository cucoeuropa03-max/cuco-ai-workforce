"""weknora knowledge integration

Revision ID: 0005
Revises: 0004
Create Date: 2026-09-22

Creates knowledge_references, knowledge_queries, knowledge_access_scopes and
knowledge_publications. Physical deletes are forbidden project-wide; every model
carries the soft-delete ``deleted_at`` column from BaseModel.
"""
from alembic import op
import sqlalchemy as sa

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None

_NOW = sa.text("CURRENT_TIMESTAMP")


def upgrade() -> None:

    op.create_table(
        "knowledge_queries",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("query_number", sa.String(50), nullable=False),
        sa.Column("case_id", sa.Integer(), nullable=True),
        sa.Column("agent_id", sa.Integer(), nullable=True),
        sa.Column("search_text", sa.Text(), nullable=False),
        sa.Column("platform", sa.String(50), nullable=True),
        sa.Column("case_type", sa.String(30), nullable=True),
        sa.Column("language", sa.String(10), nullable=True),
        sa.Column("requested_scopes", sa.JSON(), nullable=True),
        sa.Column("applied_scopes", sa.JSON(), nullable=True),
        sa.Column("result_count", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(40), nullable=False),
        sa.Column("latency_ms", sa.Integer(), nullable=True),
        sa.Column("error_code", sa.String(100), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=_NOW, nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=_NOW, nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("query_number"),
        sa.ForeignKeyConstraint(["case_id"], ["cases.id"]),
        sa.ForeignKeyConstraint(["agent_id"], ["employees.id"]),
    )
    op.create_index("ix_knowledge_queries_case_id", "knowledge_queries", ["case_id"])
    op.create_index("ix_knowledge_queries_agent_id", "knowledge_queries", ["agent_id"])
    op.create_table(
        "knowledge_references",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("case_id", sa.Integer(), nullable=True),
        sa.Column("agent_id", sa.Integer(), nullable=True),
        sa.Column("query_id", sa.Integer(), nullable=True),
        sa.Column("external_knowledge_id", sa.String(200), nullable=False),
        sa.Column("external_knowledge_base_id", sa.String(200), nullable=True),
        sa.Column("title", sa.String(500), nullable=False),
        sa.Column("scope_code", sa.String(100), nullable=True),
        sa.Column("knowledge_version", sa.String(100), nullable=True),
        sa.Column("knowledge_status", sa.String(30), nullable=False),
        sa.Column("source_url", sa.String(1000), nullable=True),
        sa.Column("source_type", sa.String(50), nullable=True),
        sa.Column("quoted_text", sa.Text(), nullable=True),
        sa.Column("relevance_score", sa.Float(), nullable=False),
        sa.Column("content_hash", sa.String(64), nullable=True),
        sa.Column("retrieved_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=_NOW, nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=_NOW, nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["case_id"], ["cases.id"]),
        sa.ForeignKeyConstraint(["agent_id"], ["employees.id"]),
        sa.ForeignKeyConstraint(["query_id"], ["knowledge_queries.id"]),
    )
    op.create_index("ix_knowledge_references_case_id", "knowledge_references", ["case_id"])
    op.create_index("ix_knowledge_references_agent_id", "knowledge_references", ["agent_id"])
    op.create_index("ix_knowledge_references_query_id", "knowledge_references", ["query_id"])
    op.create_index("ix_knowledge_references_scope_code", "knowledge_references", ["scope_code"])

    op.create_table(
        "knowledge_access_scopes",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("agent_id", sa.Integer(), nullable=False),
        sa.Column("scope_code", sa.String(100), nullable=False),
        sa.Column("can_search", sa.Boolean(), nullable=False),
        sa.Column("can_view_source", sa.Boolean(), nullable=False),
        sa.Column("can_propose_change", sa.Boolean(), nullable=False),
        sa.Column("can_publish", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=_NOW, nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=_NOW, nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["agent_id"], ["employees.id"]),
    )
    op.create_index("ix_knowledge_access_scopes_agent_id", "knowledge_access_scopes", ["agent_id"])
    op.create_index("ix_knowledge_access_scopes_scope_code", "knowledge_access_scopes", ["scope_code"])

    op.create_table(
        "knowledge_publications",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("publication_number", sa.String(50), nullable=False),
        sa.Column("approval_id", sa.Integer(), nullable=True),
        sa.Column("lesson_reference", sa.String(200), nullable=True),
        sa.Column("target_scope_code", sa.String(100), nullable=False),
        sa.Column("operation_type", sa.String(30), nullable=False),
        sa.Column("payload_hash", sa.String(64), nullable=True),
        sa.Column("external_operation_id", sa.String(200), nullable=True),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("requested_by", sa.String(100), nullable=True),
        sa.Column("published_by", sa.String(100), nullable=True),
        sa.Column("requested_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("error_code", sa.String(100), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=_NOW, nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=_NOW, nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("publication_number"),
        sa.ForeignKeyConstraint(["approval_id"], ["approvals.id"]),
    )
    op.create_index("ix_knowledge_publications_approval_id", "knowledge_publications", ["approval_id"])


def downgrade() -> None:
    op.drop_index("ix_knowledge_publications_approval_id", table_name="knowledge_publications")
    op.drop_table("knowledge_publications")
    op.drop_index("ix_knowledge_access_scopes_scope_code", table_name="knowledge_access_scopes")
    op.drop_index("ix_knowledge_access_scopes_agent_id", table_name="knowledge_access_scopes")
    op.drop_table("knowledge_access_scopes")
    op.drop_index("ix_knowledge_queries_agent_id", table_name="knowledge_queries")
    op.drop_index("ix_knowledge_queries_case_id", table_name="knowledge_queries")
    op.drop_table("knowledge_queries")
    op.drop_index("ix_knowledge_references_scope_code", table_name="knowledge_references")
    op.drop_index("ix_knowledge_references_query_id", table_name="knowledge_references")
    op.drop_index("ix_knowledge_references_agent_id", table_name="knowledge_references")
    op.drop_index("ix_knowledge_references_case_id", table_name="knowledge_references")
    op.drop_table("knowledge_references")
