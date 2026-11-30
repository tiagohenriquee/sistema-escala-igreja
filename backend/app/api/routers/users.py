"""Responsáveis com acesso ao painel do ministério."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import current_ministry, current_user, get_db_session
from app.core.security import hash_password, normalize_username, password_problem
from app.models import User
from app.schemas.auth import UserCreate, UserOut, UserUpdate

router = APIRouter(prefix="/users", tags=["users"])


def _get_user(db: Session, ministry: str, user_id: int) -> User:
    user = db.get(User, user_id)
    if user is None or user.ministry != ministry:
        raise HTTPException(status_code=404, detail="Usuário não encontrado")
    return user


def _check_password(password: str) -> None:
    problem = password_problem(password)
    if problem:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=problem)


@router.get("", response_model=list[UserOut])
def list_users(db: Session = Depends(get_db_session), ministry: str = Depends(current_ministry)):
    stmt = select(User).where(User.ministry == ministry).order_by(func.lower(User.name))
    return list(db.scalars(stmt))


@router.post("", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: UserCreate,
    db: Session = Depends(get_db_session),
    ministry: str = Depends(current_ministry),
):
    username = normalize_username(payload.username)
    if db.scalars(select(User.id).where(User.username == username)).first() is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Esse usuário já existe")
    _check_password(payload.password)
    user = User(
        ministry=ministry,
        username=username,
        name=payload.name,
        password_hash=hash_password(payload.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.patch("/{user_id}", response_model=UserOut)
def update_user(
    user_id: int,
    payload: UserUpdate,
    db: Session = Depends(get_db_session),
    ministry: str = Depends(current_ministry),
    me: User = Depends(current_user),
):
    user = _get_user(db, ministry, user_id)

    if payload.name is not None:
        user.name = payload.name

    if payload.is_active is not None and payload.is_active != user.is_active:
        if not payload.is_active and user.id == me.id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="Você não pode desativar a si mesmo"
            )
        user.is_active = payload.is_active
        if not payload.is_active:
            user.token_version += 1  # derruba as sessões abertas

    if payload.password is not None:
        if user.id == me.id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Para trocar a sua própria senha use “Alterar senha”",
            )
        _check_password(payload.password)
        user.password_hash = hash_password(payload.password)
        user.token_version += 1

    db.commit()
    db.refresh(user)
    return user
