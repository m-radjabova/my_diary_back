"""add watched_count to doramas

Revision ID: 20260629_0002
Revises: 20260627_0001
Create Date: 2026-06-29 22:58:00
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "20260629_0002"
down_revision: Union[str, Sequence[str], None] = "20260627_0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("doramas", sa.Column("watched_count", sa.Integer(), nullable=False, server_default="0"))
    op.alter_column("doramas", "watched_count", server_default=None)


def downgrade() -> None:
    op.drop_column("doramas", "watched_count")
