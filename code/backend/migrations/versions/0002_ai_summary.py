"""add optional AI summary to handoffs

Revision ID: 0002
Revises: 0001
Create Date: 2026-11-28
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0002"
down_revision: Union[str, None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("handoffs", sa.Column("ai_summary", sa.Text(), nullable=False, server_default=""))
    op.add_column("handoffs", sa.Column("ai_model", sa.String(length=80), nullable=False, server_default=""))


def downgrade() -> None:
    op.drop_column("handoffs", "ai_model")
    op.drop_column("handoffs", "ai_summary")
