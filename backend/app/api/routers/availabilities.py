from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import current_ministry, get_db_session
from app.schemas.availability import AvailabilityOut, AvailabilityUpsertRequest
from app.services.availability_service import AvailabilityService
from app.services.member_service import MemberService
from app.services.slot_service import SlotService

router = APIRouter(prefix="/availabilities", tags=["availabilities"])


@router.get("", response_model=list[AvailabilityOut])
def list_availabilities(
    db: Session = Depends(get_db_session),
    ministry: str = Depends(current_ministry),
):
    service = AvailabilityService(db, ministry)
    return service.list_all()


@router.put("/member/{member_id}", status_code=status.HTTP_204_NO_CONTENT)
def upsert_availabilities(
    member_id: int,
    payload: AvailabilityUpsertRequest,
    db: Session = Depends(get_db_session),
    ministry: str = Depends(current_ministry),
):
    member_service = MemberService(db, ministry)
    member = member_service.get_member(member_id)
    if not member:
        raise HTTPException(status_code=404, detail="Integrante não encontrado")

    # Só dias do próprio ministério.
    valid_slot_ids = {slot.id for slot in SlotService(db, ministry).list_slots()}
    if any(item.slot_id not in valid_slot_ids for item in payload.items):
        raise HTTPException(status_code=400, detail="Dia inválido para este ministério")

    service = AvailabilityService(db, ministry)
    # Se o mesmo dia vier repetido, vale o último.
    service.upsert_many(member_id, {item.slot_id: item.is_available for item in payload.items})
    db.commit()
    return None
