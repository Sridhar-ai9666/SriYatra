"""add_user_avatar_fields

Revision ID: bc3e4f5a6b7c
Revises: ab2f9fad5f40
Create Date: 2026-11-28 16:35:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "bc3e4f5a6b7c"
down_revision: Union[str, None] = "ab2f9fad5f40"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    insp = sa.inspect(conn)
    if "users" not in set(insp.get_table_names()):
        return
    cols = {c["name"] for c in insp.get_columns("users")}
    if "avatar_path" not in cols:
        op.add_column("users", sa.Column("avatar_path", sa.String(length=255), nullable=True))
    if "avatar_updated_at" not in cols:
        op.add_column("users", sa.Column("avatar_updated_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    conn = op.get_bind()
    insp = sa.inspect(conn)
    if "users" not in set(insp.get_table_names()):
        return
    cols = {c["name"] for c in insp.get_columns("users")}
    if "avatar_updated_at" in cols:
        op.drop_column("users", "avatar_updated_at")
    if "avatar_path" in cols:
        op.drop_column("users", "avatar_path")
