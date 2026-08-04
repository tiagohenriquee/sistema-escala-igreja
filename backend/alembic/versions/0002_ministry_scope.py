"""separa os dados por ministério (mídia / louvor)

Revision ID: 0002_ministry_scope
Revises: 0001_initial
Create Date: 2026-08-03

Acrescenta a coluna ``ministry`` nas tabelas "donas" dos dados. As tabelas de
ligação (member_roles, slot_roles, availabilities, schedule_items,
assignment_history) herdam o escopo pelas chaves estrangeiras.

Tudo o que já existe é marcado como "midia", que era o único ministério antes.
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0002_ministry_scope"
down_revision = "0001_initial"
branch_labels = None
depends_on = None

SCOPED_TABLES = ("members", "roles", "service_slots", "schedules")


def upgrade() -> None:
    for table in SCOPED_TABLES:
        op.add_column(
            table,
            sa.Column("ministry", sa.String(length=20), nullable=False, server_default="midia"),
        )
        op.create_index(f"ix_{table}_ministry", table, ["ministry"])
        # O default do banco existe só para preencher as linhas antigas; daqui em
        # diante quem informa o ministério é a aplicação.
        op.alter_column(table, "ministry", server_default=None)

    # Nome da função e código do dia passam a ser únicos por ministério.
    op.drop_constraint("roles_name_key", "roles", type_="unique")
    op.create_unique_constraint("uq_role_ministry_name", "roles", ["ministry", "name"])

    op.drop_constraint("service_slots_code_key", "service_slots", type_="unique")
    op.create_unique_constraint("uq_slot_ministry_code", "service_slots", ["ministry", "code"])


def downgrade() -> None:
    op.drop_constraint("uq_slot_ministry_code", "service_slots", type_="unique")
    op.create_unique_constraint("service_slots_code_key", "service_slots", ["code"])

    op.drop_constraint("uq_role_ministry_name", "roles", type_="unique")
    op.create_unique_constraint("roles_name_key", "roles", ["name"])

    for table in SCOPED_TABLES:
        op.drop_index(f"ix_{table}_ministry", table_name=table)
        op.drop_column(table, "ministry")
