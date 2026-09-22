"""baseline

Revision ID: 0001
Revises:
Create Date: 2026-09-22

Phase 0 baseline. No business tables yet — this migration only establishes the
alembic_version table, proving the migration pipeline works end-to-end.
"""
from alembic import op
import sqlalchemy as sa

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
