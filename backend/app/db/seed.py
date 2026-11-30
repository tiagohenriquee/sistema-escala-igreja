from sqlalchemy import select, text
from sqlalchemy.orm import Session

import logging

from app.core.config import get_settings
from app.core.ministries import LOUVOR, MIDIA, get_ministry
from app.core.security import hash_password, normalize_username, password_problem
from app.db.session import SessionLocal
from app.models import Role, ServiceSlot, SlotRole, User

logger = logging.getLogger(__name__)

_DEFAULT_PASSWORDS = {"change-me", "change-me-in-production", ""}

# Dias da semana atendidos — os mesmos para os dois ministérios.
# (código, rótulo, dia da semana [0=segunda], ordem)
SLOT_DATA = [
    ("WEDNESDAY", "Quarta-feira", 2, 1),
    ("SUNDAY_EBD", "EBD", 6, 2),
    ("SUNDAY_FIRST_SERVICE", "1º Culto", 6, 3),
    ("SUNDAY_SECOND_SERVICE", "2º Culto", 6, 4),
]

MIDIA_ROLES = ["Sonoplasta", "Storymaker", "Fotos", "Videomaker"]

LOUVOR_ROLES = [
    "Baterista",
    "Guitarrista",
    "Tecladista",
    "Baixista",
    "Violão",
    "Backing Vocal",
    "Vocalista",
]

# Quais funções entram em cada dia. O responsável ajusta depois em "Dias da Escala".
MINISTRY_SEED = {
    MIDIA: {
        "roles": MIDIA_ROLES,
        "slots": SLOT_DATA,
        "slot_roles": {
            "WEDNESDAY": ["Sonoplasta", "Storymaker", "Fotos"],
            "SUNDAY_EBD": ["Sonoplasta", "Storymaker"],
            "SUNDAY_FIRST_SERVICE": ["Sonoplasta", "Storymaker", "Fotos"],
            "SUNDAY_SECOND_SERVICE": ["Sonoplasta", "Videomaker", "Storymaker", "Fotos"],
        },
    },
    LOUVOR: {
        "roles": LOUVOR_ROLES,
        "slots": SLOT_DATA,
        "slot_roles": {code: LOUVOR_ROLES for code, *_ in SLOT_DATA},
    },
}


def _seed_ministry(db: Session, ministry: str, data: dict) -> None:
    # Só popula ministério vazio. Antes rodava a cada boot e recriava dias
    # excluídos e funções que o responsável tinha tirado de um dia.
    has_data = db.scalars(
        select(Role.id).where(Role.ministry == ministry).limit(1)
    ).first() or db.scalars(
        select(ServiceSlot.id).where(ServiceSlot.ministry == ministry).limit(1)
    ).first()
    if has_data:
        return

    roles: dict[str, Role] = {}
    for name in data["roles"]:
        role = db.scalars(
            select(Role).where(Role.ministry == ministry, Role.name == name)
        ).first()
        if role is None:
            role = Role(ministry=ministry, name=name)
            db.add(role)
        roles[name] = role

    slots: dict[str, ServiceSlot] = {}
    for code, label, day, order in data["slots"]:
        slot = db.scalars(
            select(ServiceSlot).where(ServiceSlot.ministry == ministry, ServiceSlot.code == code)
        ).first()
        if slot is None:
            slot = ServiceSlot(
                ministry=ministry,
                code=code,
                label=label,
                day_of_week=day,
                order=order,
                is_active=True,
            )
            db.add(slot)
        slots[code] = slot

    db.flush()

    existing = {(item.slot_id, item.role_id) for item in db.query(SlotRole).all()}
    for slot_code, role_names in data["slot_roles"].items():
        slot = slots[slot_code]
        for order, role_name in enumerate(role_names, start=1):
            role = roles[role_name]
            if (slot.id, role.id) not in existing:
                db.add(SlotRole(slot_id=slot.id, role_id=role.id, order=order))


def seed(db: Session) -> None:
    # Antes de inserir: bancos antigos têm funções/dias com IDs explícitos e a
    # sequence parada em 1, o que faria a primeira inserção colidir.
    _resync_sequences(db)

    for ministry, data in MINISTRY_SEED.items():
        _seed_ministry(db, ministry, data)

    bootstrap_users(db)
    db.commit()


def bootstrap_users(db: Session) -> None:
    """Cria o primeiro usuário de cada ministério a partir do ambiente.

    Só age em ministério que ainda não tem nenhum usuário — depois disso as
    variáveis ADMIN_*/LOUVOR_* são ignoradas e tudo é gerido pelo painel.
    """
    settings = get_settings()
    accounts = (
        (MIDIA, settings.admin_username, settings.admin_password),
        (LOUVOR, settings.louvor_username, settings.louvor_password),
    )
    for ministry, raw_username, password in accounts:
        if db.scalars(select(User.id).where(User.ministry == ministry)).first() is not None:
            continue
        username = normalize_username(raw_username)
        if not username:
            raise RuntimeError(f"Usuário inicial vazio para o ministério {ministry}")
        if db.scalars(select(User.id).where(User.username == username)).first() is not None:
            raise RuntimeError(
                f"O usuário inicial '{username}' de {ministry} já existe em outro ministério"
            )
        if settings.is_production and password in _DEFAULT_PASSWORDS:
            raise RuntimeError(
                f"Defina uma senha real para o primeiro usuário de {ministry} "
                "(ADMIN_PASSWORD / LOUVOR_PASSWORD) antes de subir em produção"
            )
        problem = password_problem(password)
        if problem:
            logger.warning("Senha inicial fraca para %s: %s — troque pelo painel", ministry, problem)
        db.add(
            User(
                ministry=ministry,
                username=username,
                name=f"Responsável {get_ministry(ministry).label}",
                password_hash=hash_password(password),
            )
        )
        logger.info("Usuário inicial '%s' criado para %s", username, ministry)
        db.flush()


def _resync_sequences(db: Session) -> None:
    """Advance auto-increment sequences past the rows seeded with explicit IDs.

    Bancos criados antes da separação por ministério receberam funções/dias com
    IDs explícitos, o que não move a sequence do Postgres — a primeira linha
    criada pelo app colidiria em id=1.
    """
    if db.bind is None or db.bind.dialect.name != "postgresql":
        return
    for table in ("roles", "service_slots"):
        db.execute(
            text(
                f"SELECT setval(pg_get_serial_sequence('{table}', 'id'), "
                f"COALESCE((SELECT MAX(id) FROM {table}), 1), "
                f"(SELECT MAX(id) IS NOT NULL FROM {table}))"
            )
        )
    db.commit()


if __name__ == "__main__":
    session = SessionLocal()
    try:
        seed(session)
        print("Seed concluída")
    finally:
        session.close()
