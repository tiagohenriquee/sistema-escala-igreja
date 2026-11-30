from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import current_ministry, get_db_session
from app.models import ServiceSlot
from app.schemas.slot import SlotCreate, SlotDeleteOut, SlotOut, SlotRoleRef, SlotUpdate
from app.services.slot_service import SlotService

router = APIRouter(prefix="/slots", tags=["slots"])


def build_slot_out(slot: ServiceSlot) -> SlotOut:
    roles = [
        SlotRoleRef(id=sr.role.id, name=sr.role.name, quantity=sr.quantity)
        for sr in sorted(slot.roles, key=lambda sr: sr.order)
        if sr.role
    ]
    return SlotOut(
        id=slot.id,
        code=slot.code,
        label=slot.label,
        day_of_week=slot.day_of_week,
        order=slot.order,
        is_active=slot.is_active,
        roles=roles,
    )


@router.get("", response_model=list[SlotOut])
def list_slots(
    db: Session = Depends(get_db_session),
    ministry: str = Depends(current_ministry),
):
    service = SlotService(db, ministry)
    return [build_slot_out(slot) for slot in service.list_slots()]


@router.post("", response_model=SlotOut, status_code=status.HTTP_201_CREATED)
def create_slot(
    payload: SlotCreate,
    db: Session = Depends(get_db_session),
    ministry: str = Depends(current_ministry),
):
    service = SlotService(db, ministry)
    try:
        slot = service.create_slot(
            label=payload.label,
            day_of_week=payload.day_of_week,
            order=payload.order,
            is_active=payload.is_active,
            roles=payload.roles,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    db.commit()
    slot = service.get(slot.id)
    return build_slot_out(slot)


@router.put("/{slot_id}", response_model=SlotOut)
def update_slot(
    slot_id: int,
    payload: SlotUpdate,
    db: Session = Depends(get_db_session),
    ministry: str = Depends(current_ministry),
):
    service = SlotService(db, ministry)
    slot = service.get(slot_id)
    if not slot:
        raise HTTPException(status_code=404, detail="Dia não encontrado")
    try:
        service.update_slot(
            slot,
            label=payload.label,
            day_of_week=payload.day_of_week,
            order=payload.order,
            is_active=payload.is_active,
            roles=payload.roles,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    db.commit()
    slot = service.get(slot_id)
    return build_slot_out(slot)


@router.delete("/{slot_id}", response_model=SlotDeleteOut)
def delete_slot(
    slot_id: int,
    db: Session = Depends(get_db_session),
    ministry: str = Depends(current_ministry),
):
    """Exclui o dia; se ele já aparece em escalas/histórico, apenas desativa."""
    service = SlotService(db, ministry)
    slot = service.get(slot_id)
    if not slot:
        raise HTTPException(status_code=404, detail="Dia não encontrado")
    deleted = service.delete_slot(slot)
    db.commit()
    return SlotDeleteOut(deleted=deleted, deactivated=not deleted)
