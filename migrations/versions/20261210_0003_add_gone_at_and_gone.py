"""Add gone_at to offers and gone to source runs.

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-10

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0003"
down_revision: str | Sequence[str] | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column("offers", sa.Column("gone_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column(
        "source_runs", sa.Column("gone", sa.Integer(), nullable=False, server_default="0")
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("source_runs", "gone")
    op.drop_column("offers", "gone_at")
