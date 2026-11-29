"""wards and nurse-to-ward assignments

Revision ID: 0003
Revises: 0002
Create Date: 2026-11-29
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0003"
down_revision: Union[str, None] = "0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table("wards", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("name", sa.String(60), nullable=False, unique=True))
    op.create_index("ix_wards_name", "wards", ["name"], unique=True)
    op.create_table(
        "nurse_wards",
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("ward_id", sa.Integer(), sa.ForeignKey("wards.id", ondelete="CASCADE"), primary_key=True),
    )


def downgrade() -> None:
    op.drop_table("nurse_wards")
    op.drop_index("ix_wards_name", table_name="wards")
    op.drop_table("wards")
