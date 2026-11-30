from __future__ import annotations

import re

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.ministries import DEFAULT_MINISTRY
from app.models import AssignmentHistory, Role, ScheduleItem, ServiceSlot, SlotRole
from app.schemas.slot import SlotRoleInput


class SlotService:
    def __init__(self, db: Session, ministry: str = DEFAULT_MINISTRY) -> None:
        self.db = db
        self.ministry = ministry

    def list_slots(self) -> list[ServiceSlot]:
        stmt = (
            select(ServiceSlot)
            .options(joinedload(ServiceSlot.roles).joinedload(SlotRole.role))
            .where(ServiceSlot.ministry == self.ministry)
            .order_by(ServiceSlot.order, ServiceSlot.id)
        )
        return self.db.execute(stmt).unique().scalars().all()

    def get(self, slot_id: int) -> ServiceSlot | None:
        stmt = (
            select(ServiceSlot)
            .options(joinedload(ServiceSlot.roles).joinedload(SlotRole.role))
            .where(ServiceSlot.id == slot_id, ServiceSlot.ministry == self.ministry)
        )
        return self.db.execute(stmt).unique().scalars().first()

    def _slugify(self, label: str) -> str:
        slug = re.sub(r"[^A-Za-z0-9]+", "_", label).strip("_").upper()
        return slug or "DIA"

    def _unique_code(self, base: str, exclude_id: int | None = None) -> str:
        # O código só precisa ser único dentro do ministério.
        stmt = select(ServiceSlot.code).where(ServiceSlot.ministry == self.ministry)
        if exclude_id is not None:
            stmt = stmt.where(ServiceSlot.id != exclude_id)
        existing = set(self.db.scalars(stmt))
        if base not in existing:
            return base
        suffix = 2
        while f"{base}_{suffix}" in existing:
            suffix += 1
        return f"{base}_{suffix}"

    def _replace_roles(self, slot: ServiceSlot, roles: list[SlotRoleInput]) -> None:
        self.db.query(SlotRole).filter(SlotRole.slot_id == slot.id).delete()
        role_ids = [item.role_id for item in roles]
        valid_ids = set(
            self.db.scalars(
                select(Role.id).where(Role.id.in_(role_ids), Role.ministry == self.ministry)
            )
        )
        if set(role_ids) - valid_ids:
            raise ValueError("Função inválida para este ministério")
        for order, item in enumerate(roles):
            if item.role_id in valid_ids:
                self.db.add(
                    SlotRole(
                        slot_id=slot.id,
                        role_id=item.role_id,
                        order=order,
                        quantity=item.quantity,
                    )
                )

    def create_slot(
        self,
        *,
        label: str,
        day_of_week: int | None,
        order: int,
        is_active: bool,
        roles: list[SlotRoleInput],
    ) -> ServiceSlot:
        slot = ServiceSlot(
            ministry=self.ministry,
            code=self._unique_code(self._slugify(label)),
            label=label,
            day_of_week=day_of_week,
            order=order,
            is_active=is_active,
        )
        self.db.add(slot)
        self.db.flush()
        self._replace_roles(slot, roles)
        self.db.flush()
        return slot

    def update_slot(
        self,
        slot: ServiceSlot,
        *,
        label: str | None = None,
        day_of_week: int | None = None,
        order: int | None = None,
        is_active: bool | None = None,
        roles: list[SlotRoleInput] | None = None,
    ) -> ServiceSlot:
        if label is not None:
            slot.label = label
        if day_of_week is not None:
            slot.day_of_week = day_of_week
        if order is not None:
            slot.order = order
        if is_active is not None:
            slot.is_active = is_active
        self.db.add(slot)
        if roles is not None:
            self._replace_roles(slot, roles)
        self.db.flush()
        return slot

    def delete_slot(self, slot: ServiceSlot) -> bool:
        """Exclui o dia ou, se ele já foi usado, só desativa.

        Excluir de verdade apagaria em cascata as vagas das escalas antigas e o
        histórico de rodízio. Devolve True se excluiu, False se desativou.
        """
        used = self.db.scalars(
            select(ScheduleItem.id).where(ScheduleItem.slot_id == slot.id).limit(1)
        ).first() or self.db.scalars(
            select(AssignmentHistory.id).where(AssignmentHistory.slot_id == slot.id).limit(1)
        ).first()
        if used:
            slot.is_active = False
            self.db.add(slot)
            self.db.flush()
            return False
        self.db.delete(slot)
        self.db.flush()
        return True
        self.db.flush()
