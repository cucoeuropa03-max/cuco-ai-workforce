"""customer service workbench

Revision ID: 0015
Revises: 0014
Create Date: 2026-12-04

Adds the customer-service conversations and human-approved replies used by
agent.tiojose.es. Only a reply a human marked as sent is ever synced to WeKnora.
"""
from alembic import op
import sqlalchemy as sa

revision = "0015"
down_revision = "0014"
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
        "cs_conversations",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("platform", sa.String(30), nullable=False),
        sa.Column("customer_name", sa.String(255), nullable=False),
        sa.Column("customer_reference", sa.String(255), nullable=True),
        sa.Column("order_reference", sa.String(255), nullable=True),
        sa.Column("language", sa.String(10), nullable=False, server_default="es"),
        sa.Column("intent", sa.String(100), nullable=True),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="OPEN"),
        sa.Column("assigned_to", sa.String(255), nullable=True),
        sa.Column("last_activity_at", sa.DateTime(timezone=True), nullable=True),
        *_base_cols(),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_cs_conversations_platform", "cs_conversations", ["platform"])
    op.create_index("ix_cs_conversations_status", "cs_conversations", ["status"])

    op.create_table(
        "cs_replies",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("conversation_id", sa.Integer(), nullable=False),
        sa.Column("draft_text", sa.Text(), nullable=True),
        sa.Column("final_text", sa.Text(), nullable=True),
        sa.Column("knowledge_hits", sa.JSON(), nullable=True),
        sa.Column("model_id", sa.String(150), nullable=True),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("sent_by", sa.String(255), nullable=True),
        sa.Column("kb_sync_status", sa.String(20), nullable=False, server_default="PENDING"),
        sa.Column("kb_document_id", sa.String(200), nullable=True),
        sa.Column("kb_error", sa.Text(), nullable=True),
        sa.Column("content_hash", sa.String(64), nullable=True),
        *_base_cols(),
        sa.ForeignKeyConstraint(["conversation_id"], ["cs_conversations.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_cs_replies_conversation_id", "cs_replies", ["conversation_id"])
    op.create_index("ix_cs_replies_kb_sync_status", "cs_replies", ["kb_sync_status"])
    op.create_index("ix_cs_replies_content_hash", "cs_replies", ["content_hash"])


def downgrade() -> None:
    op.drop_table("cs_replies")
    op.drop_table("cs_conversations")
