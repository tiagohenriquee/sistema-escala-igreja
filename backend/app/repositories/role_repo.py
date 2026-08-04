from __future__ import annotations

from sqlalchemy import select

from app.models import Role
from app.repositories.base import BaseRepository


class RoleRepository(BaseRepository):
    def list(self) -> list[Role]:
        stmt = select(Role).where(Role.ministry == self.ministry).order_by(Role.name)
        return list(self.db.scalars(stmt))

    def get(self, role_id: int) -> Role | None:
        stmt = select(Role).where(Role.id == role_id, Role.ministry == self.ministry)
        return self.db.scalars(stmt).first()

    def create(self, role: Role) -> Role:
        role.ministry = self.ministry
        self.db.add(role)
        self.db.flush()
        return role

    def update(self, role: Role) -> Role:
        self.db.add(role)
        self.db.flush()
        return role
