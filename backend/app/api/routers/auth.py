import logging
from datetime import datetime, timezone
from functools import lru_cache

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.api.deps import AuthContext, current_user, get_db_session, require_auth
from app.core.config import get_settings
from app.core.login_guard import LoginGuard
from app.core.ministries import get_ministry
from app.core.security import (
    authenticate,
    create_access_token,
    hash_password,
    normalize_username,
    password_problem,
    verify_password,
)
from app.models import User
from app.schemas.auth import ChangePasswordRequest, LoginRequest, SessionOut, TokenOut

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["auth"])

INVALID_CREDENTIALS = "Usuário ou senha incorretos"


@lru_cache
def get_login_guard() -> LoginGuard:
    settings = get_settings()
    return LoginGuard(
        max_failures_per_user=settings.login_max_failures_per_user,
        max_failures_per_ip=settings.login_max_failures_per_ip,
        window_seconds=settings.login_failure_window_seconds,
        lockout_seconds=settings.login_lockout_seconds,
    )


def _client_ip(request: Request) -> str:
    # Atrás do proxy do Render o uvicorn roda com --proxy-headers, então
    # request.client já é o IP real do visitante.
    return request.client.host if request.client else "unknown"


def _too_many_attempts(retry_after: int) -> HTTPException:
    minutes = max(1, round(retry_after / 60))
    return HTTPException(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        detail=f"Muitas tentativas de login. Tente novamente em {minutes} min.",
        headers={"Retry-After": str(retry_after)},
    )


def _token_out(user: User) -> TokenOut:
    ministry = get_ministry(user.ministry)
    return TokenOut(
        access_token=create_access_token(user),
        expires_in=get_settings().jwt_expires_minutes * 60,
        ministry=ministry.slug,
        ministry_label=ministry.label,
        name=user.name,
        username=user.username,
    )


@router.post(
    "/login",
    response_model=TokenOut,
    responses={401: {"description": "Credenciais inválidas"}, 429: {"description": "Bloqueio temporário"}},
)
def login(
    payload: LoginRequest,
    request: Request,
    db: Session = Depends(get_db_session),
    guard: LoginGuard = Depends(get_login_guard),
):
    ip = _client_ip(request)
    username_key = normalize_username(payload.username)

    retry_after = guard.retry_after(ip, username_key)
    if retry_after:
        logger.warning("Login bloqueado temporariamente (ip=%s, usuário=%r)", ip, username_key)
        raise _too_many_attempts(retry_after)

    user = authenticate(db, payload.username, payload.password)
    if user is None:
        guard.register_failure(ip, username_key)
        logger.info("Falha de login (ip=%s, usuário=%r)", ip, username_key)
        retry_after = guard.retry_after(ip, username_key)
        if retry_after:
            raise _too_many_attempts(retry_after)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=INVALID_CREDENTIALS,
            headers={"WWW-Authenticate": "Bearer"},
        )

    guard.register_success(ip, username_key)
    user.last_login_at = datetime.now(timezone.utc)
    db.commit()
    logger.info("Login ok (ip=%s, usuário=%s, ministério=%s)", ip, user.username, user.ministry)
    return _token_out(user)


@router.get("/me", response_model=SessionOut)
def me(auth: AuthContext = Depends(require_auth)):
    """Valida o token atual e devolve quem está logado."""
    ministry = get_ministry(auth.ministry)
    return SessionOut(
        user_id=auth.user_id,
        username=auth.username,
        name=auth.name,
        ministry=ministry.slug,
        ministry_label=ministry.label,
        expires_at=auth.expires_at,
    )


@router.post("/change-password", response_model=TokenOut)
def change_password(
    payload: ChangePasswordRequest,
    user: User = Depends(current_user),
    db: Session = Depends(get_db_session),
):
    """Troca a própria senha. Encerra as outras sessões e devolve um token novo."""
    if not verify_password(payload.current_password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Senha atual incorreta")
    problem = password_problem(payload.new_password)
    if problem:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=problem)
    if payload.new_password == payload.current_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="A nova senha deve ser diferente da atual"
        )
    user.password_hash = hash_password(payload.new_password)
    user.token_version += 1
    db.commit()
    logger.info("Senha trocada (usuário=%s)", user.username)
    return _token_out(user)


@router.post("/logout-all", status_code=status.HTTP_204_NO_CONTENT)
def logout_all(user: User = Depends(current_user), db: Session = Depends(get_db_session)):
    """Sai de todos os dispositivos (invalida todos os tokens deste usuário)."""
    user.token_version += 1
    db.commit()
    return None
