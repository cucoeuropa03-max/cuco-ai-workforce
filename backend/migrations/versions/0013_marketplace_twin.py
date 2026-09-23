"""marketplace digital twin / event bus / selector registry

Revision ID: 0013
Revises: 0012
Create Date: 2026-09-23

Creates the Phase 11 twin, event bus and selector registry tables.
"""
from alembic import op
import sqlalchemy as sa

revision = "0013"
down_revision = "0012"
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
        "marketplace_states",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("platform", sa.String(20), nullable=False),
        sa.Column("state_kind", sa.String(20), nullable=False),
        sa.Column("reference", sa.String(200), nullable=False),
        sa.Column("status", sa.String(50), nullable=True),
        sa.Column("payload", sa.JSON(), nullable=True),
        sa.Column("last_synced_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("source", sa.String(50), nullable=True),
        *_base_cols(),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_marketplace_states_platform", "marketplace_states", ["platform"])
    op.create_index("ix_marketplace_states_state_kind", "marketplace_states", ["state_kind"])
    op.create_index("ix_marketplace_states_reference", "marketplace_states", ["reference"])

    op.create_table(
        "marketplace_events",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("event_id", sa.String(100), nullable=False),
        sa.Column("event_type", sa.String(30), nullable=False),
        sa.Column("platform", sa.String(20), nullable=False),
        sa.Column("aggregate_type", sa.String(50), nullable=True),
        sa.Column("aggregate_id", sa.String(200), nullable=True),
        sa.Column("payload", sa.JSON(), nullable=True),
        sa.Column("processed", sa.Boolean(), nullable=False),
        sa.Column("processed_at", sa.DateTime(timezone=True), nullable=True),
        *_base_cols(),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("event_id"),
    )
    op.create_index("ix_marketplace_events_event_id", "marketplace_events", ["event_id"])
    op.create_index("ix_marketplace_events_event_type", "marketplace_events", ["event_type"])
    op.create_index("ix_marketplace_events_platform", "marketplace_events", ["platform"])

    op.create_table(
        "marketplace_selectors",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("platform", sa.String(20), nullable=False),
        sa.Column("page", sa.String(100), nullable=False),
        sa.Column("selector_key", sa.String(100), nullable=False),
        sa.Column("selector_value", sa.String(500), nullable=False),
        sa.Column("selector_version", sa.String(20), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("last_verified_at", sa.DateTime(timezone=True), nullable=True),
        *_base_cols(),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_marketplace_selectors_platform", "marketplace_selectors", ["platform"])


def downgrade() -> None:
    op.drop_index("ix_marketplace_selectors_platform", table_name="marketplace_selectors")
    op.drop_table("marketplace_selectors")
    op.drop_index("ix_marketplace_events_platform", table_name="marketplace_events")
    op.drop_index("ix_marketplace_events_event_type", table_name="marketplace_events")
    op.drop_index("ix_marketplace_events_event_id", table_name="marketplace_events")
    op.drop_table("marketplace_events")
    op.drop_index("ix_marketplace_states_reference", table_name="marketplace_states")
    op.drop_index("ix_marketplace_states_state_kind", table_name="marketplace_states")
    op.drop_index("ix_marketplace_states_platform", table_name="marketplace_states")
    op.drop_table("marketplace_states")
