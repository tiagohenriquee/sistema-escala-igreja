"""link pessoal de disponibilidade por integrante

Revision ID: 0005_availability_link
Revises: 0004_users
Create Date: 2026-12-01

- ``members.availability_token``: token aleatório do link que o integrante usa,
  sem login, para marcar a própria disponibilidade (único; nulo = sem link).
- ``members.availability_self_updated_at``: quando o integrante salvou pela última vez.
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0005_availability_link"
down_revision = "0004_users"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("members", sa.Column("availability_token", sa.String(64), nullable=True))
    op.add_column(
        "members",
        sa.Column("availability_self_updated_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_members_availability_token", "members", ["availability_token"], unique=True)


def downgrade() -> None:
    op.drop_index("ix_members_availability_token", table_name="members")
    op.drop_column("members", "availability_self_updated_at")
    op.drop_column("members", "availability_token")
