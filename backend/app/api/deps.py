from collections.abc import Generator
from dataclasses import dataclass

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.ministries import DEFAULT_MINISTRY, MINISTRIES
from app.core.security import credentials_version, decode_access_token
from app.db.session import get_db

# auto_error=False: sem header devolvemos 401 (com WWW-Authenticate) em vez do
# 403 padrão do FastAPI, assim o painel trata tudo como "sessão expirada".
_bearer = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class AuthContext:
    username: str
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
) -> AuthContext:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise _unauthorized("Autenticação necessária")
    try:
        payload = decode_access_token(credentials.credentials)
    except jwt.PyJWTError as exc:
        raise _unauthorized() from exc

    # Tokens emitidos antes da separação por ministério não têm a claim.
    ministry = payload.get("ministry") or DEFAULT_MINISTRY
    if ministry not in MINISTRIES:
        raise _unauthorized()

    # Senha da conta trocada depois que o token foi emitido → token revogado.
    if payload.get("cv") != credentials_version(ministry):
        raise _unauthorized()

    return AuthContext(
        username=str(payload.get("sub", "")),
        ministry=ministry,
        expires_at=int(payload["exp"]),
    )


def current_ministry(auth: AuthContext = Depends(require_auth)) -> str:
    """Slug do ministério do usuário logado — escopo de todos os dados."""
    return auth.ministry
