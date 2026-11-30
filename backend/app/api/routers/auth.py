import logging
from functools import lru_cache

from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.api.deps import AuthContext, require_auth
from app.core.config import get_settings
from app.core.login_guard import LoginGuard
from app.core.ministries import get_ministry
from app.core.security import authenticate, create_access_token, normalize_username
from app.schemas.auth import LoginRequest, SessionOut, TokenOut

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


@router.post(
    "/login",
    response_model=TokenOut,
    responses={401: {"description": "Credenciais inválidas"}, 429: {"description": "Bloqueio temporário"}},
)
def login(
    payload: LoginRequest,
    request: Request,
    guard: LoginGuard = Depends(get_login_guard),
):
    ip = _client_ip(request)
    username_key = normalize_username(payload.username)

    retry_after = guard.retry_after(ip, username_key)
    if retry_after:
        logger.warning("Login bloqueado temporariamente (ip=%s, usuário=%r)", ip, username_key)
        raise _too_many_attempts(retry_after)

    ministry_slug = authenticate(payload.username, payload.password)
    if ministry_slug is None:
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
    ministry = get_ministry(ministry_slug)
    token = create_access_token(subject=username_key, ministry=ministry.slug)
    logger.info("Login ok (ip=%s, ministério=%s)", ip, ministry.slug)
    return TokenOut(
        access_token=token,
        expires_in=get_settings().jwt_expires_minutes * 60,
        ministry=ministry.slug,
        ministry_label=ministry.label,
    )


@router.get("/me", response_model=SessionOut)
def me(auth: AuthContext = Depends(require_auth)):
    """Valida o token atual e devolve quem está logado."""
    ministry = get_ministry(auth.ministry)
    return SessionOut(
        username=auth.username,
        ministry=ministry.slug,
        ministry_label=ministry.label,
        expires_at=auth.expires_at,
    )
