from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import joinedload

from app.models import Member, MemberRole, Role
from app.repositories.base import BaseRepository


class MemberRepository(BaseRepository):
    def list(self) -> list[Member]:
        stmt = select(Member).where(Member.ministry == self.ministry).order_by(Member.name)
        return list(self.db.scalars(stmt))

    def get(self, member_id: int) -> Member | None:
        stmt = select(Member).where(Member.id == member_id, Member.ministry == self.ministry)
        return self.db.scalars(stmt).first()

    def list_with_roles(self) -> list[Member]:
        stmt = (
            select(Member)
            .options(joinedload(Member.roles).joinedload(MemberRole.role))
            .where(Member.ministry == self.ministry)
            .order_by(Member.name)
        )
        return self.db.execute(stmt).unique().scalars().all()

    def get_with_roles(self, member_id: int) -> Member | None:
        stmt = (
            select(Member)
            .options(joinedload(Member.roles).joinedload(MemberRole.role))
            .where(Member.id == member_id, Member.ministry == self.ministry)
        )
        return self.db.execute(stmt).unique().scalars().first()

    def create(self, member: Member) -> Member:
        member.ministry = self.ministry
        self.db.add(member)
        self.db.flush()
        return member

    def update(self, member: Member) -> Member:
        self.db.add(member)
        self.db.flush()
        return member

    def set_active(self, member: Member, is_active: bool) -> Member:
        member.is_active = is_active
        self.db.add(member)
        self.db.flush()
        return member

    def replace_roles(self, member: Member, role_ids: list[int]) -> None:
        # Só funções do próprio ministério podem ser atribuídas — valida antes de
        # apagar qualquer coisa, para não deixar o integrante sem funções.
        wanted = list(dict.fromkeys(role_ids))
        valid_ids = set(
            self.db.scalars(
                select(Role.id).where(Role.id.in_(wanted), Role.ministry == self.ministry)
            )
        )
        if set(wanted) - valid_ids:
            raise ValueError("Função inválida para este ministério")
        self.db.query(MemberRole).filter(MemberRole.member_id == member.id).delete()
        for role_id in wanted:
            self.db.add(MemberRole(member_id=member.id, role_id=role_id))
        self.db.flush()
