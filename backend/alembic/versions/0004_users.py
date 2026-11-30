"""usuários individuais por ministério + autoria das escalas

Revision ID: 0004_users
Revises: 0003_role_quantity
Create Date: 2026-11-30

- ``users``: um login por responsável, com senha em hash (scrypt). Os usuários
  iniciais são criados pelo seed a partir de ADMIN_*/LOUVOR_* do ambiente.
- ``schedules.created_by_id / updated_by_id / approved_by_id``: quem gerou,
  editou por último e aprovou cada escala.
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0004_users"
down_revision = "0003_role_quantity"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("ministry", sa.String(20), nullable=False),
        sa.Column("username", sa.String(128), nullable=False),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("token_version", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint("username", name="uq_users_username"),
    )
    op.create_index("ix_users_id", "users", ["id"])
    op.create_index("ix_users_ministry", "users", ["ministry"])

    for column in ("created_by_id", "updated_by_id", "approved_by_id"):
        op.add_column("schedules", sa.Column(column, sa.Integer(), nullable=True))
        op.create_foreign_key(
            f"fk_schedules_{column}_users",
            "schedules",
            "users",
            [column],
            ["id"],
            ondelete="SET NULL",
        )


def downgrade() -> None:
    for column in ("created_by_id", "updated_by_id", "approved_by_id"):
        op.drop_constraint(f"fk_schedules_{column}_users", "schedules", type_="foreignkey")
        op.drop_column("schedules", column)
    op.drop_index("ix_users_ministry", table_name="users")
    op.drop_index("ix_users_id", table_name="users")
    op.drop_table("users")
