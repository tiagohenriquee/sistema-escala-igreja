from collections.abc import Generator
from dataclasses import dataclass

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.ministries import MINISTRIES
from app.core.security import decode_access_token
from app.db.session import get_db
from app.models import User

# auto_error=False: sem header devolvemos 401 (com WWW-Authenticate) em vez do
# 403 padrão do FastAPI, assim o painel trata tudo como "sessão expirada".
_bearer = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class AuthContext:
    user_id: int
    username: str
    name: str
    ministry: str
    expires_at: int


def _unauthorized(detail: str = "Sessão inválida ou expirada. Faça login novamente.") -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_db_session() -> Generator[Session, None, None]:
    yield from get_db()


def require_auth(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: Session = Depends(get_db_session),
) -> AuthContext:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise _unauthorized("Autenticação necessária")
    try:
        payload = decode_access_token(credentials.credentials)
        user_id = int(payload["sub"])
    except (jwt.PyJWTError, ValueError, TypeError) as exc:
        raise _unauthorized() from exc

    user = db.get(User, user_id)
    # Usuário removido/desativado, senha trocada ou "sair de todos" → token revogado.
    if (
        user is None
        or not user.is_active
        or user.token_version != payload.get("tv")
        or user.ministry != payload.get("ministry")
        or user.ministry not in MINISTRIES
    ):
        raise _unauthorized()

    return AuthContext(
        user_id=user.id,
        username=user.username,
        name=user.name,
        ministry=user.ministry,
        expires_at=int(payload["exp"]),
    )


def current_ministry(auth: AuthContext = Depends(require_auth)) -> str:
    """Slug do ministério do usuário logado — escopo de todos os dados."""
    return auth.ministry


def current_user(auth: AuthContext = Depends(require_auth), db: Session = Depends(get_db_session)) -> User:
    user = db.get(User, auth.user_id)
    if user is None:  # pragma: no cover — require_auth já garantiu
        raise _unauthorized()
    return user
