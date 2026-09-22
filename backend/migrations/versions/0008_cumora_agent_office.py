"""cumora agent office + dashboard

Revision ID: 0008
Revises: 0007
Create Date: 2026-09-22

Creates the Phase 7 collaboration/outbox tables. All business models carry the
soft-delete ``deleted_at`` column; webhook events are append-only (Base).
"""
from alembic import op
import sqlalchemy as sa

revision = "0008"
down_revision = "0007"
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
        "case_rooms",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("case_id", sa.Integer(), nullable=False),
        sa.Column("room_code", sa.String(100), nullable=False),
        sa.Column("display_name", sa.String(200), nullable=False),
        sa.Column("external_room_id", sa.String(200), nullable=True),
        sa.Column("external_channel_id", sa.String(200), nullable=True),
        sa.Column("room_type", sa.String(30), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("sync_status", sa.String(20), nullable=False),
        sa.Column("created_by", sa.String(100), nullable=True),
        sa.Column("last_activity_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_synced_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("archived_at", sa.DateTime(timezone=True), nullable=True),
        *_base_cols(),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("room_code"),
        sa.ForeignKeyConstraint(["case_id"], ["cases.id"]),
    )
    op.create_index("ix_case_rooms_case_id", "case_rooms", ["case_id"])
    op.create_index("ix_case_rooms_status", "case_rooms", ["status"])
    op.create_index("ix_case_rooms_sync_status", "case_rooms", ["sync_status"])

    op.create_table(
        "case_discussions",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("case_id", sa.Integer(), nullable=False),
        sa.Column("case_room_id", sa.Integer(), nullable=True),
        sa.Column("thread_type", sa.String(30), nullable=False),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("external_thread_id", sa.String(200), nullable=True),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("created_by", sa.String(100), nullable=True),
        *_base_cols(),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["case_id"], ["cases.id"]),
        sa.ForeignKeyConstraint(["case_room_id"], ["case_rooms.id"]),
    )
    op.create_index("ix_case_discussions_case_id", "case_discussions", ["case_id"])
    op.create_index("ix_case_discussions_case_room_id", "case_discussions", ["case_room_id"])

    op.create_table(
        "discussion_messages",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("discussion_id", sa.Integer(), nullable=False),
        sa.Column("author_type", sa.String(10), nullable=False),
        sa.Column("author_agent_id", sa.Integer(), nullable=True),
        sa.Column("author_human_id", sa.String(100), nullable=True),
        sa.Column("message_type", sa.String(30), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("structured_payload", sa.JSON(), nullable=True),
        sa.Column("external_message_id", sa.String(200), nullable=True),
        sa.Column("sync_status", sa.String(20), nullable=False),
        *_base_cols(),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["discussion_id"], ["case_discussions.id"]),
        sa.ForeignKeyConstraint(["author_agent_id"], ["employees.id"]),
    )
    op.create_index("ix_discussion_messages_discussion_id", "discussion_messages", ["discussion_id"])

    op.create_table(
        "agent_activities",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("agent_id", sa.Integer(), nullable=True),
        sa.Column("agent_code", sa.String(100), nullable=True),
        sa.Column("activity_type", sa.String(40), nullable=False),
        sa.Column("case_id", sa.Integer(), nullable=True),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=True),
        sa.Column("external_activity_id", sa.String(200), nullable=True),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        *_base_cols(),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["agent_id"], ["employees.id"]),
        sa.ForeignKeyConstraint(["case_id"], ["cases.id"]),
    )
    op.create_index("ix_agent_activities_agent_id", "agent_activities", ["agent_id"])
    op.create_index("ix_agent_activities_activity_type", "agent_activities", ["activity_type"])
    op.create_index("ix_agent_activities_case_id", "agent_activities", ["case_id"])

    op.create_table(
        "office_notifications",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("notification_code", sa.String(50), nullable=False),
        sa.Column("recipient_type", sa.String(20), nullable=False),
        sa.Column("recipient_agent_id", sa.Integer(), nullable=True),
        sa.Column("recipient_human_id", sa.String(100), nullable=True),
        sa.Column("channel_code", sa.String(100), nullable=True),
        sa.Column("case_id", sa.Integer(), nullable=True),
        sa.Column("entity_type", sa.String(50), nullable=True),
        sa.Column("entity_id", sa.Integer(), nullable=True),
        sa.Column("notification_type", sa.String(40), nullable=False),
        sa.Column("severity", sa.String(20), nullable=False),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("action_url", sa.String(500), nullable=True),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("read_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("external_notification_id", sa.String(200), nullable=True),
        sa.Column("sync_status", sa.String(20), nullable=False),
        *_base_cols(),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("notification_code"),
        sa.ForeignKeyConstraint(["recipient_agent_id"], ["employees.id"]),
        sa.ForeignKeyConstraint(["case_id"], ["cases.id"]),
    )
    op.create_index("ix_office_notifications_recipient_agent_id", "office_notifications", ["recipient_agent_id"])
    op.create_index("ix_office_notifications_notification_type", "office_notifications", ["notification_type"])

    op.create_table(
        "integration_outbox_events",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("event_id", sa.String(100), nullable=False),
        sa.Column("integration_type", sa.String(20), nullable=False),
        sa.Column("aggregate_type", sa.String(50), nullable=False),
        sa.Column("aggregate_id", sa.Integer(), nullable=False),
        sa.Column("event_type", sa.String(60), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("attempt_count", sa.Integer(), nullable=False),
        sa.Column("next_attempt_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_attempt_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("processed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("error_code", sa.String(100), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        *_base_cols(),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("event_id"),
    )
    op.create_index("ix_integration_outbox_events_status", "integration_outbox_events", ["status"])

    op.create_table(
        "cumora_channel_mappings",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("channel_code", sa.String(100), nullable=False),
        sa.Column("display_name", sa.String(200), nullable=False),
        sa.Column("description", sa.String(500), nullable=True),
        sa.Column("external_channel_id", sa.String(200), nullable=True),
        sa.Column("read_only", sa.Boolean(), nullable=False),
        sa.Column("write_enabled", sa.Boolean(), nullable=False),
        sa.Column("auto_create", sa.Boolean(), nullable=False),
        sa.Column("last_synced_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("sync_status", sa.String(20), nullable=False),
        *_base_cols(),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("channel_code"),
    )

    op.create_table(
        "cumora_webhook_events",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("event_id", sa.String(100), nullable=False),
        sa.Column("event_type", sa.String(60), nullable=False),
        sa.Column("timestamp", sa.Integer(), nullable=False),
        sa.Column("actor", sa.String(100), nullable=True),
        sa.Column("payload", sa.JSON(), nullable=True),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("received_at", sa.DateTime(timezone=True), server_default=_NOW, nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("event_id"),
    )
    op.create_index("ix_cumora_webhook_events_event_id", "cumora_webhook_events", ["event_id"])


def downgrade() -> None:
    op.drop_index("ix_cumora_webhook_events_event_id", table_name="cumora_webhook_events")
    op.drop_table("cumora_webhook_events")
    op.drop_table("cumora_channel_mappings")
    op.drop_index("ix_integration_outbox_events_status", table_name="integration_outbox_events")
    op.drop_table("integration_outbox_events")
    op.drop_index("ix_office_notifications_notification_type", table_name="office_notifications")
    op.drop_index("ix_office_notifications_recipient_agent_id", table_name="office_notifications")
    op.drop_table("office_notifications")
    op.drop_index("ix_agent_activities_case_id", table_name="agent_activities")
    op.drop_index("ix_agent_activities_activity_type", table_name="agent_activities")
    op.drop_index("ix_agent_activities_agent_id", table_name="agent_activities")
    op.drop_table("agent_activities")
    op.drop_index("ix_discussion_messages_discussion_id", table_name="discussion_messages")
    op.drop_table("discussion_messages")
    op.drop_index("ix_case_discussions_case_room_id", table_name="case_discussions")
    op.drop_index("ix_case_discussions_case_id", table_name="case_discussions")
    op.drop_table("case_discussions")
    op.drop_index("ix_case_rooms_sync_status", table_name="case_rooms")
    op.drop_index("ix_case_rooms_status", table_name="case_rooms")
    op.drop_index("ix_case_rooms_case_id", table_name="case_rooms")
    op.drop_table("case_rooms")
