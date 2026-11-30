from datetime import date, datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.core.ministries import DEFAULT_MINISTRY, get_ministry
from app.domain.scheduling import (
    AssignmentRecord,
    MemberConstraints,
    MemberProfile,
    RoleDefinition,
    ScheduleInput,
    SlotDefinition,
    generate_schedule,
)
from app.domain.whatsapp.formatter import format_whatsapp_message
from app.domain.whatsapp.types import WhatsappItem
from app.models import (
    AssignmentHistory,
    Member,
    MemberRole,
    Role,
    Schedule,
    ScheduleItem,
    ScheduleStatus,
    ServiceSlot,
    SlotRole,
)
from app.repositories.schedule_repo import ScheduleRepository
from app.repositories.slot_repo import SlotRepository


class ScheduleService:
    def __init__(self, db: Session, ministry: str = DEFAULT_MINISTRY) -> None:
        self.db = db
        self.ministry = ministry
        self.repo = ScheduleRepository(db, ministry)
        self.slot_repo = SlotRepository(db, ministry)
        self.settings = get_settings()

    def list_schedules(self) -> list[Schedule]:
        return self.repo.list()

    def get_schedule(self, schedule_id: int) -> Schedule | None:
        return self.repo.get(schedule_id)

    def _build_input(self, week_start_date: date) -> ScheduleInput:
        slots = self.slot_repo.list_active_with_roles()
        slot_defs: list[SlotDefinition] = []
        for slot in slots:
            role_defs = [
                RoleDefinition(
                    id=slot_role.role.id,
                    name=slot_role.role.name,
                    order=slot_role.order,
                    quantity=slot_role.quantity,
                )
                for slot_role in slot.roles
            ]
            slot_defs.append(
                SlotDefinition(
                    id=slot.id,
                    code=slot.code,
                    label=slot.label,
                    day_of_week=slot.day_of_week,
                    order=slot.order,
                    roles=role_defs,
                )
            )
        all_slot_ids = {slot.id for slot in slots}

        stmt = (
            select(Member)
            .options(
                joinedload(Member.roles),
                joinedload(Member.availabilities),
                joinedload(Member.constraints),
            )
            .where(Member.ministry == self.ministry)
        )
        members = self.db.execute(stmt).unique().scalars().all()

        member_profiles: list[MemberProfile] = []
        for member in members:
            role_ids = {member_role.role_id for member_role in member.roles}
            availability = {availability.slot_id: availability.is_available for availability in member.availabilities}
            if not availability:
                availability = {slot_id: True for slot_id in all_slot_ids}
            constraints_model = member.constraints
            if constraints_model is None:
                constraints = MemberConstraints(
                    max_assignments_per_day=1,
                    max_assignments_per_week=2,
                    allow_multiple_roles_same_slot=False,
                )
            else:
                constraints = MemberConstraints(
                    max_assignments_per_day=constraints_model.max_assignments_per_day,
                    max_assignments_per_week=constraints_model.max_assignments_per_week,
                    allow_multiple_roles_same_slot=constraints_model.allow_multiple_roles_same_slot,
                )

            member_profiles.append(
                MemberProfile(
                    id=member.id,
                    name=member.name,
                    is_active=member.is_active,
                    role_ids=role_ids,
                    availability=availability,
                    constraints=constraints,
                )
            )

        history_cutoff = week_start_date - timedelta(days=self.settings.scheduling_history_days)
        history_stmt = (
            select(AssignmentHistory)
            .join(Member, AssignmentHistory.member_id == Member.id)
            .where(
                AssignmentHistory.assigned_date >= history_cutoff,
                Member.ministry == self.ministry,
            )
        )
        history_records = list(self.db.scalars(history_stmt))
        history: list[AssignmentRecord] = [
            AssignmentRecord(
                member_id=record.member_id,
                role_id=record.role_id,
                slot_id=record.slot_id,
                assigned_date=record.assigned_date,
            )
            for record in history_records
        ]

        return ScheduleInput(
            week_start_date=week_start_date,
            slots=slot_defs,
            members=member_profiles,
            history=history,
        )

    def get_by_week(self, week_start_date: date) -> Schedule | None:
        stmt = select(Schedule).where(
            Schedule.week_start_date == week_start_date,
            Schedule.ministry == self.ministry,
        )
        return self.db.scalars(stmt).first()

    def generate_schedule(self, week_start_date: date, user_id: int | None = None) -> Schedule:
        if self.get_by_week(week_start_date) is not None:
            raise ValueError(f"Já existe uma escala para a semana de {week_start_date.isoformat()}")

        schedule = Schedule(
            ministry=self.ministry,
            week_start_date=week_start_date,
            status=ScheduleStatus.DRAFT,
            created_by_id=user_id,
            updated_by_id=user_id,
        )
        self.repo.create(schedule)

        schedule_input = self._build_input(week_start_date)
        result = generate_schedule(schedule_input, seed=self.settings.scheduling_seed)

        items: list[ScheduleItem] = [
            ScheduleItem(
                schedule_id=schedule.id,
                slot_id=item.slot_id,
                role_id=item.role_id,
                member_id=item.member_id,
            )
            for item in result.items
        ]
        self.repo.replace_items(schedule, items)
        return schedule

    def _member_has_role(self, member_id: int, role_id: int) -> bool:
        stmt = (
            select(MemberRole)
            .join(Member, MemberRole.member_id == Member.id)
            .where(
                MemberRole.member_id == member_id,
                MemberRole.role_id == role_id,
                Member.ministry == self.ministry,
            )
        )
        return self.db.scalars(stmt).first() is not None

    def update_schedule_items(
        self, schedule: Schedule, updates: list[ScheduleItem], user_id: int | None = None
    ) -> Schedule:
        """Sincroniza os itens da escala com o payload recebido.

        - Itens com ``id`` existente são atualizados.
        - Itens sem ``id`` (ou com id que não pertence à escala) são criados.
        - Itens da escala que não aparecem no payload são removidos.

        Isso permite incluir uma função nova no dia ou excluir uma função que
        não será usada naquela escala.
        """
        existing = {item.id: item for item in schedule.items}
        schedule.updated_by_id = user_id
        keep_ids: set[int] = set()
        to_create: list[ScheduleItem] = []

        # (dia, função, integrante) já usados no payload — a mesma pessoa não pode
        # ocupar duas vagas da mesma função no mesmo dia.
        seen: set[tuple[int, int, int]] = set()

        # Dias e funções precisam ser do próprio ministério.
        slot_ids = {u.slot_id for u in updates}
        role_ids = {u.role_id for u in updates}
        valid_slots = set(
            self.db.scalars(
                select(ServiceSlot.id).where(
                    ServiceSlot.id.in_(slot_ids), ServiceSlot.ministry == self.ministry
                )
            )
        )
        valid_roles = set(
            self.db.scalars(
                select(Role.id).where(Role.id.in_(role_ids), Role.ministry == self.ministry)
            )
        )
        if slot_ids - valid_slots:
            raise ValueError("Dia inválido para este ministério")
        if role_ids - valid_roles:
            raise ValueError("Função inválida para este ministério")

        for update in updates:
            # Um integrante só pode ser escalado para uma função que ele possui.
            if update.member_id is not None and not self._member_has_role(
                update.member_id, update.role_id
            ):
                raise ValueError("Integrante não possui a função selecionada")

            if update.member_id is not None:
                key = (update.slot_id, update.role_id, update.member_id)
                if key in seen:
                    raise ValueError(
                        "O mesmo integrante não pode ocupar duas vagas da mesma função no mesmo dia."
                    )
                seen.add(key)

            item = existing.get(update.id) if update.id is not None else None
            if item is not None:
                item.slot_id = update.slot_id
                item.role_id = update.role_id
                item.member_id = update.member_id
                self.db.add(item)
                keep_ids.add(item.id)
            else:
                to_create.append(update)

        # Remove primeiro os itens retirados, para que reabrir uma
        # (dia, função, integrante) na mesma requisição não colida com a
        # restrição de unicidade.
        for item_id, item in existing.items():
            if item_id not in keep_ids:
                self.db.delete(item)
        self.db.flush()

        for update in to_create:
            self.db.add(
                ScheduleItem(
                    schedule_id=schedule.id,
                    slot_id=update.slot_id,
                    role_id=update.role_id,
                    member_id=update.member_id,
                )
            )

        try:
            self.db.flush()
        except IntegrityError as exc:
            self.db.rollback()
            raise ValueError(
                "O mesmo integrante não pode ocupar duas vagas da mesma função no mesmo dia."
            ) from exc
        return schedule

    def approve(self, schedule: Schedule, user_id: int | None = None) -> Schedule:
        # Idempotent: approving an already-approved schedule must not duplicate history.
        if schedule.status != ScheduleStatus.DRAFT:
            return schedule

        schedule.status = ScheduleStatus.APPROVED
        schedule.approved_at = datetime.now(timezone.utc)
        schedule.approved_by_id = user_id
        self.db.add(schedule)

        for item in schedule.items:
            if item.member_id is None or item.slot is None:
                continue
            day_offset = item.slot.day_of_week or 0
            assigned_date = schedule.week_start_date + timedelta(days=day_offset)
            self.db.add(
                AssignmentHistory(
                    member_id=item.member_id,
                    role_id=item.role_id,
                    slot_id=item.slot_id,
                    schedule_id=schedule.id,
                    assigned_date=assigned_date,
                )
            )

        self.db.flush()
        return schedule

    def mark_sent(self, schedule: Schedule) -> Schedule:
        """Marca a escala como enviada ao grupo. Idempotente.

        Só escalas aprovadas podem ser enviadas; reenviar uma já enviada mantém
        a data do primeiro envio.
        """
        if schedule.status == ScheduleStatus.SENT:
            return schedule
        if schedule.status != ScheduleStatus.APPROVED:
            raise ValueError("Só é possível enviar uma escala aprovada")
        schedule.status = ScheduleStatus.SENT
        schedule.sent_at = datetime.now(timezone.utc)
        self.db.add(schedule)
        self.db.flush()
        return schedule

    def build_whatsapp_preview(self, schedule: Schedule) -> str:
        items: list[WhatsappItem] = []
        for item in schedule.items:
            if item.slot is None or item.role is None:
                continue
            role_order = next(
                (sr.order for sr in item.slot.roles if sr.role_id == item.role_id), 0
            )
            items.append(
                WhatsappItem(
                    slot_code=item.slot.code,
                    slot_label=item.slot.label,
                    role_name=item.role.name,
                    member_name=item.member.name if item.member else None,
                    slot_order=item.slot.order,
                    role_order=role_order,
                    slot_day_of_week=item.slot.day_of_week,
                )
            )
        return format_whatsapp_message(
            schedule.week_start_date,
            items,
            team_label=get_ministry(self.ministry).team_label,
        )

    def get_slot_roles(self) -> list[SlotRole]:
        stmt = (
            select(SlotRole)
            .join(ServiceSlot, SlotRole.slot_id == ServiceSlot.id)
            .where(ServiceSlot.ministry == self.ministry)
        )
        return list(self.db.scalars(stmt))
