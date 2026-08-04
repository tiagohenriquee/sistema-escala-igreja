"""permite mais de uma pessoa por função no mesmo dia

Revision ID: 0003_role_quantity
Revises: 0002_ministry_scope
Create Date: 2026-08-03

- ``slot_roles.quantity``: quantas pessoas aquela função precisa naquele dia.
- A unicidade dos itens da escala deixa de ser (escala, dia, função) e passa a
  incluir o integrante: várias vagas da mesma função convivem, mas a mesma
  pessoa não pode ocupar duas delas. Vagas em aberto têm member_id NULL, que o
  Postgres trata como sempre distinto — então continuam podendo se repetir.
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0003_role_quantity"
down_revision = "0002_ministry_scope"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "slot_roles",
        sa.Column("quantity", sa.SmallInteger(), nullable=False, server_default="1"),
    )
    # O default do banco existe só para preencher as linhas antigas.
    op.alter_column("slot_roles", "quantity", server_default=None)

    op.drop_constraint("uq_schedule_slot_role", "schedule_items", type_="unique")
    op.create_unique_constraint(
        "uq_schedule_slot_role_member",
        "schedule_items",
        ["schedule_id", "slot_id", "role_id", "member_id"],
    )


def downgrade() -> None:
    op.drop_constraint("uq_schedule_slot_role_member", "schedule_items", type_="unique")
    op.create_unique_constraint(
        "uq_schedule_slot_role", "schedule_items", ["schedule_id", "slot_id", "role_id"]
    )
    op.drop_column("slot_roles", "quantity")
