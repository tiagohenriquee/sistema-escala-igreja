from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.core.ministries import LOUVOR, MIDIA
from app.db.session import SessionLocal
from app.models import Role, ServiceSlot, SlotRole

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

    db.commit()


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
