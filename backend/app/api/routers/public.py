"""Link pessoal de disponibilidade — usado pelo integrante, sem login.

O integrante recebe um link com um token aleatório (256 bits) e marca em quais
dias pode servir. Só enxerga o próprio nome e os dias ativos da equipe; não vê
nenhum outro dado. Gerar um novo link no painel invalida o anterior.
"""

from __future__ import annotations

import re
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_db_session
from app.core.ministries import get_ministry
from app.models import Member
from app.schemas.availability import AvailabilityUpsertRequest
from app.services.availability_service import AvailabilityService
from app.services.slot_service import SlotService

router = APIRouter(prefix="/public/availability", tags=["public"])

# token_urlsafe(32) gera 43 caracteres; aceita uma folga, nada além disso.
_TOKEN_RE = re.compile(r"^[A-Za-z0-9_-]{20,64}$")
_NOT_FOUND = "Link inválido ou desativado. Peça um novo link ao responsável da equipe."


class PublicSlotOut(BaseModel):
    id: int
    label: str
    day_of_week: int | None
    is_available: bool


class PublicAvailabilityOut(BaseModel):
    member_name: str
    ministry_label: str
    team_label: str
    updated_at: datetime | None
    slots: list[PublicSlotOut]


def _member_by_token(db: Session, token: str) -> Member:
    if not _TOKEN_RE.fullmatch(token):
        raise HTTPException(status_code=404, detail=_NOT_FOUND)
    member = db.scalars(select(Member).where(Member.availability_token == token)).first()
    if member is None or not member.is_active:
        raise HTTPException(status_code=404, detail=_NOT_FOUND)
    return member


def _active_slots(db: Session, ministry: str):
    slots = [s for s in SlotService(db, ministry).list_slots() if s.is_active]
    return sorted(slots, key=lambda s: (s.order, s.id))


@router.get("/{token}", response_model=PublicAvailabilityOut)
def get_public_availability(token: str, db: Session = Depends(get_db_session)):
    member = _member_by_token(db, token)
    saved = {a.slot_id: a.is_available for a in AvailabilityService(db, member.ministry).list_by_member(member.id)}
    # Mesma regra da geração da escala: sem nada salvo = disponível em todos os dias;
    # com algo salvo, dia sem registro = indisponível.
    default = not saved
    ministry = get_ministry(member.ministry)
    return PublicAvailabilityOut(
        member_name=member.name,
        ministry_label=ministry.label,
        team_label=ministry.team_label,
        updated_at=member.availability_self_updated_at,
        slots=[
            PublicSlotOut(
                id=slot.id,
                label=slot.label,
                day_of_week=slot.day_of_week,
                is_available=saved.get(slot.id, default),
            )
            for slot in _active_slots(db, member.ministry)
        ],
    )


@router.put("/{token}", status_code=status.HTTP_204_NO_CONTENT)
def save_public_availability(
    token: str,
    payload: AvailabilityUpsertRequest,
    db: Session = Depends(get_db_session),
):
    member = _member_by_token(db, token)
    valid = {slot.id for slot in _active_slots(db, member.ministry)}
    if any(item.slot_id not in valid for item in payload.items):
        raise HTTPException(status_code=400, detail="Dia inválido. Atualize a página e tente de novo.")
    values = {item.slot_id: item.is_available for item in payload.items}
    # Grava todos os dias ativos: o que não veio conta como indisponível,
    # para o resultado ser exatamente o que a pessoa viu na tela.
    for slot_id in valid:
        values.setdefault(slot_id, False)
    AvailabilityService(db, member.ministry).upsert_many(member.id, values)
    member.availability_self_updated_at = datetime.now(timezone.utc)
    db.commit()
    return None
