import secrets
from datetime import datetime, timezone

from fastapi import APIRouter, Body, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import current_ministry, get_db_session
from app.models import Member
from app.schemas.member import (
    AvailabilityLinkOut,
    BulkAvailabilityLinkOut,
    MemberCreate,
    MemberOut,
    MemberUpdate,
    MemberWithRolesOut,
    RoleRef,
)
from app.services.member_service import MemberService

router = APIRouter(prefix="/members", tags=["members"])


@router.get("", response_model=list[MemberWithRolesOut])
def list_members(
    db: Session = Depends(get_db_session),
    ministry: str = Depends(current_ministry),
):
    service = MemberService(db, ministry)
    members = service.list_members_with_roles()
    return [build_member_with_roles(m) for m in members]


@router.post("", response_model=MemberWithRolesOut, status_code=status.HTTP_201_CREATED)
def create_member(
    payload: MemberCreate,
    db: Session = Depends(get_db_session),
    ministry: str = Depends(current_ministry),
):
    service = MemberService(db, ministry)
    member = Member(**payload.model_dump())
    service.create_member(member)
    db.commit()
    member = service.get_member_with_roles(member.id)
    if not member:
        raise HTTPException(status_code=404, detail="Integrante não encontrado")
    return build_member_with_roles(member)


@router.get("/{member_id}", response_model=MemberWithRolesOut)
def get_member(
    member_id: int,
    db: Session = Depends(get_db_session),
    ministry: str = Depends(current_ministry),
):
    service = MemberService(db, ministry)
    member = service.get_member_with_roles(member_id)
    if not member:
        raise HTTPException(status_code=404, detail="Integrante não encontrado")
    return build_member_with_roles(member)


@router.put("/{member_id}", response_model=MemberWithRolesOut)
def update_member(
    member_id: int,
    payload: MemberUpdate,
    db: Session = Depends(get_db_session),
    ministry: str = Depends(current_ministry),
):
    service = MemberService(db, ministry)
    member = service.get_member(member_id)
    if not member:
        raise HTTPException(status_code=404, detail="Integrante não encontrado")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(member, key, value)
    service.update_member(member)
    db.commit()
    member = service.get_member_with_roles(member_id)
    if not member:
        raise HTTPException(status_code=404, detail="Integrante não encontrado")
    return build_member_with_roles(member)


@router.patch("/{member_id}/active", response_model=MemberWithRolesOut)
def set_member_active(
    member_id: int,
    is_active: bool,
    db: Session = Depends(get_db_session),
    ministry: str = Depends(current_ministry),
):
    service = MemberService(db, ministry)
    member = service.get_member(member_id)
    if not member:
        raise HTTPException(status_code=404, detail="Integrante não encontrado")
    service.set_active(member, is_active)
    db.commit()
    member = service.get_member_with_roles(member_id)
    if not member:
        raise HTTPException(status_code=404, detail="Integrante não encontrado")
    return build_member_with_roles(member)


@router.put("/{member_id}/roles", status_code=status.HTTP_204_NO_CONTENT)
def replace_member_roles(
    member_id: int,
    role_ids: list[int] = Body(...),
    db: Session = Depends(get_db_session),
    ministry: str = Depends(current_ministry),
):
    service = MemberService(db, ministry)
    member = service.get_member(member_id)
    if not member:
        raise HTTPException(status_code=404, detail="Integrante não encontrado")
    try:
        service.replace_roles(member, role_ids)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    db.commit()
    return None


@router.post("/{member_id}/availability-link", response_model=AvailabilityLinkOut)
def create_availability_link(
    member_id: int,
    db: Session = Depends(get_db_session),
    ministry: str = Depends(current_ministry),
):
    """Gera (ou troca) o link pessoal de disponibilidade. O link anterior deixa de funcionar."""
    service = MemberService(db, ministry)
    member = service.get_member(member_id)
    if not member:
        raise HTTPException(status_code=404, detail="Integrante não encontrado")
    member.availability_token = secrets.token_urlsafe(32)
    # O link que foi enviado antes parou de funcionar: o pedido precisa ser refeito.
    member.availability_requested_at = None
    db.commit()
    return AvailabilityLinkOut(token=member.availability_token)


@router.post("/availability-links", response_model=list[BulkAvailabilityLinkOut])
def create_missing_availability_links(
    db: Session = Depends(get_db_session),
    ministry: str = Depends(current_ministry),
):
    """Gera o link de todos os integrantes ativos que ainda não têm. Não troca links existentes."""
    created: list[BulkAvailabilityLinkOut] = []
    for member in MemberService(db, ministry).list_members():
        if member.is_active and not member.availability_token:
            member.availability_token = secrets.token_urlsafe(32)
            created.append(BulkAvailabilityLinkOut(member_id=member.id, token=member.availability_token))
    db.commit()
    return created


@router.post("/{member_id}/availability-link/requested", response_model=MemberWithRolesOut)
def mark_availability_requested(
    member_id: int,
    db: Session = Depends(get_db_session),
    ministry: str = Depends(current_ministry),
):
    """Registra que o link foi enviado agora: o integrante passa a contar como "aguardando resposta"."""
    service = MemberService(db, ministry)
    member = service.get_member(member_id)
    if not member:
        raise HTTPException(status_code=404, detail="Integrante não encontrado")
    if not member.availability_token:
        raise HTTPException(status_code=400, detail="Gere o link antes de enviar.")
    member.availability_requested_at = datetime.now(timezone.utc)
    db.commit()
    member = service.get_member_with_roles(member_id)
    return build_member_with_roles(member)


@router.delete("/{member_id}/availability-link", status_code=status.HTTP_204_NO_CONTENT)
def revoke_availability_link(
    member_id: int,
    db: Session = Depends(get_db_session),
    ministry: str = Depends(current_ministry),
):
    service = MemberService(db, ministry)
    member = service.get_member(member_id)
    if not member:
        raise HTTPException(status_code=404, detail="Integrante não encontrado")
    member.availability_token = None
    member.availability_requested_at = None
    db.commit()
    return None


def build_member_with_roles(member: Member) -> MemberWithRolesOut:
    base = MemberOut.model_validate(member)
    roles = [RoleRef.model_validate(member_role.role) for member_role in member.roles if member_role.role]
    return MemberWithRolesOut(**base.model_dump(), roles=roles)
