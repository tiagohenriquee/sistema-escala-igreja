"""quando a disponibilidade foi pedida ao integrante

Revision ID: 0006_availability_requested
Revises: 0005_availability_link
Create Date: 2026-12-01

- ``members.availability_requested_at``: última vez que o responsável enviou
  (ou copiou) o link pedindo a disponibilidade. Junto com
  ``availability_self_updated_at`` diz quem ainda não respondeu à rodada atual.
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0006_availability_requested"
down_revision = "0005_availability_link"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "members",
        sa.Column("availability_requested_at", sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("members", "availability_requested_at")
