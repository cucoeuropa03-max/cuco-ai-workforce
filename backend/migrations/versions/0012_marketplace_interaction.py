"""marketplace interaction layer

Revision ID: 0012
Revises: 0011
Create Date: 2026-09-23

Creates the Phase 11 marketplace tables (profiles, skills, change events). No
cookie or auth state is stored — only controlled references.
"""
from alembic import op
import sqlalchemy as sa

revision = "0012"
down_revision = "0011"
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
        "marketplace_profiles",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("platform", sa.String(20), nullable=False),
        sa.Column("profile_code", sa.String(100), nullable=False),
        sa.Column("browser_profile", sa.String(200), nullable=True),
        sa.Column("state_storage", sa.String(500), nullable=True),
        sa.Column("download_directory", sa.String(500), nullable=True),
        sa.Column("allowed_actions", sa.JSON(), nullable=True),
        sa.Column("allowed_domains", sa.JSON(), nullable=True),
        sa.Column("status", sa.String(20), nullable=False),
        *_base_cols(),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("profile_code"),
    )
    op.create_index("ix_marketplace_profiles_platform", "marketplace_profiles", ["platform"])
    op.create_index("ix_marketplace_profiles_profile_code", "marketplace_profiles", ["profile_code"])

    op.create_table(
        "marketplace_skills",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("skill_code", sa.String(100), nullable=False),
        sa.Column("platform", sa.String(20), nullable=False),
        sa.Column("domain", sa.String(20), nullable=False),
        sa.Column("action_code", sa.String(100), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        *_base_cols(),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("skill_code"),
    )
    op.create_index("ix_marketplace_skills_skill_code", "marketplace_skills", ["skill_code"])
    op.create_index("ix_marketplace_skills_platform", "marketplace_skills", ["platform"])

    op.create_table(
        "marketplace_change_events",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("platform", sa.String(20), nullable=False),
        sa.Column("change_type", sa.String(30), nullable=False),
        sa.Column("page_url", sa.String(500), nullable=True),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("severity", sa.String(20), nullable=False),
        sa.Column("detected_at", sa.DateTime(timezone=True), nullable=False),
        *_base_cols(),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_marketplace_change_events_platform", "marketplace_change_events", ["platform"])
    op.create_index("ix_marketplace_change_events_change_type", "marketplace_change_events", ["change_type"])


def downgrade() -> None:
    op.drop_index("ix_marketplace_change_events_change_type", table_name="marketplace_change_events")
    op.drop_index("ix_marketplace_change_events_platform", table_name="marketplace_change_events")
    op.drop_table("marketplace_change_events")
    op.drop_index("ix_marketplace_skills_platform", table_name="marketplace_skills")
    op.drop_index("ix_marketplace_skills_skill_code", table_name="marketplace_skills")
    op.drop_table("marketplace_skills")
    op.drop_index("ix_marketplace_profiles_profile_code", table_name="marketplace_profiles")
    op.drop_index("ix_marketplace_profiles_platform", table_name="marketplace_profiles")
    op.drop_table("marketplace_profiles")
