"""human interaction hub

Revision ID: 0010
Revises: 0009
Create Date: 2026-09-23

Creates the Phase 9 human-identity and channel tables. No table stores a
channel secret (those live in backend env vars). Inbound events are append-only.
"""
from alembic import op
import sqlalchemy as sa

revision = "0010"
down_revision = "0009"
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
        "human_users",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_code", sa.String(50), nullable=False),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("email", sa.String(200), nullable=True),
        sa.Column("phone", sa.String(50), nullable=True),
        sa.Column("role", sa.String(20), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("notification_preferences", sa.JSON(), nullable=True),
        sa.Column("approval_rights", sa.JSON(), nullable=True),
        sa.Column("knowledge_rights", sa.JSON(), nullable=True),
        sa.Column("timezone", sa.String(50), nullable=True),
        *_base_cols(),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_code"),
    )
    op.create_index("ix_human_users_user_code", "human_users", ["user_code"])

    op.create_table(
        "human_channel_identities",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("human_user_id", sa.Integer(), nullable=False),
        sa.Column("channel_code", sa.String(20), nullable=False),
        sa.Column("external_identity", sa.String(200), nullable=False),
        sa.Column("is_primary", sa.Boolean(), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        *_base_cols(),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["human_user_id"], ["human_users.id"]),
    )
    op.create_index("ix_human_channel_identities_human_user_id",
                    "human_channel_identities", ["human_user_id"])

    op.create_table(
        "channel_configurations",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("channel_code", sa.String(20), nullable=False),
        sa.Column("mode", sa.String(20), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        sa.Column("configuration", sa.JSON(), nullable=True),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("last_health_check_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_error_code", sa.String(100), nullable=True),
        *_base_cols(),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("channel_code"),
    )
    op.create_index("ix_channel_configurations_channel_code",
                    "channel_configurations", ["channel_code"])

    op.create_table(
        "human_notifications",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("notification_code", sa.String(50), nullable=False),
        sa.Column("human_user_id", sa.Integer(), nullable=False),
        sa.Column("category", sa.String(20), nullable=False),
        sa.Column("priority", sa.String(20), nullable=False),
        sa.Column("subject", sa.String(255), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("entity_type", sa.String(50), nullable=True),
        sa.Column("entity_id", sa.Integer(), nullable=True),
        sa.Column("case_id", sa.Integer(), nullable=True),
        sa.Column("approval_id", sa.Integer(), nullable=True),
        sa.Column("task_id", sa.Integer(), nullable=True),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("action_url", sa.String(500), nullable=True),
        sa.Column("read_at", sa.String(50), nullable=True),
        *_base_cols(),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("notification_code"),
        sa.ForeignKeyConstraint(["human_user_id"], ["human_users.id"]),
        sa.ForeignKeyConstraint(["case_id"], ["cases.id"]),
        sa.ForeignKeyConstraint(["approval_id"], ["approvals.id"]),
        sa.ForeignKeyConstraint(["task_id"], ["tasks.id"]),
    )
    op.create_index("ix_human_notifications_human_user_id",
                    "human_notifications", ["human_user_id"])
    op.create_index("ix_human_notifications_category", "human_notifications", ["category"])

    op.create_table(
        "channel_deliveries",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("notification_id", sa.Integer(), nullable=False),
        sa.Column("channel_code", sa.String(20), nullable=False),
        sa.Column("channel_identity", sa.String(200), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("external_message_id", sa.String(200), nullable=True),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("clicked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("error_code", sa.String(100), nullable=True),
        sa.Column("error_message", sa.String(500), nullable=True),
        *_base_cols(),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["notification_id"], ["human_notifications.id"]),
    )
    op.create_index("ix_channel_deliveries_notification_id",
                    "channel_deliveries", ["notification_id"])

    op.create_table(
        "channel_inbound_events",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("event_id", sa.String(100), nullable=False),
        sa.Column("channel_code", sa.String(20), nullable=False),
        sa.Column("action", sa.String(30), nullable=False),
        sa.Column("human_user_id", sa.Integer(), nullable=True),
        sa.Column("entity_type", sa.String(50), nullable=True),
        sa.Column("entity_id", sa.Integer(), nullable=True),
        sa.Column("payload", sa.JSON(), nullable=True),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("event_id"),
        sa.ForeignKeyConstraint(["human_user_id"], ["human_users.id"]),
    )
    op.create_index("ix_channel_inbound_events_event_id", "channel_inbound_events", ["event_id"])
    op.create_index("ix_channel_inbound_events_action", "channel_inbound_events", ["action"])


def downgrade() -> None:
    op.drop_index("ix_channel_inbound_events_action", table_name="channel_inbound_events")
    op.drop_index("ix_channel_inbound_events_event_id", table_name="channel_inbound_events")
    op.drop_table("channel_inbound_events")
    op.drop_index("ix_channel_deliveries_notification_id", table_name="channel_deliveries")
    op.drop_table("channel_deliveries")
    op.drop_index("ix_human_notifications_category", table_name="human_notifications")
    op.drop_index("ix_human_notifications_human_user_id", table_name="human_notifications")
    op.drop_table("human_notifications")
    op.drop_index("ix_channel_configurations_channel_code", table_name="channel_configurations")
    op.drop_table("channel_configurations")
    op.drop_index("ix_human_channel_identities_human_user_id", table_name="human_channel_identities")
    op.drop_table("human_channel_identities")
    op.drop_index("ix_human_users_user_code", table_name="human_users")
    op.drop_table("human_users")
