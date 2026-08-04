from fastapi import APIRouter, HTTPException, status

from app.core.ministries import get_ministry
from app.core.security import authenticate, create_access_token
from app.schemas.auth import LoginRequest, TokenOut

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenOut)
def login(payload: LoginRequest):
    ministry_slug = authenticate(payload.username, payload.password)
    if ministry_slug is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciais inválidas",
        )
    ministry = get_ministry(ministry_slug)
    token = create_access_token(subject=payload.username, ministry=ministry.slug)
    return TokenOut(
        access_token=token,
        ministry=ministry.slug,
        ministry_label=ministry.label,
    )
