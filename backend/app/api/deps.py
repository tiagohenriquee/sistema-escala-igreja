from collections.abc import Generator
from dataclasses import dataclass

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.ministries import DEFAULT_MINISTRY, MINISTRIES
from app.core.security import decode_access_token
from app.db.session import get_db

_bearer = HTTPBearer(auto_error=True)


@dataclass(frozen=True)
class AuthContext:
    username: str
    ministry: str


def get_db_session() -> Generator[Session, None, None]:
    yield from get_db()


def require_auth(
    credentials: HTTPAuthorizationCredentials = Depends(_bearer),
) -> AuthContext:
    try:
        payload = decode_access_token(credentials.credentials)
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido ou expirado",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    # Tokens emitidos antes da separação por ministério não têm a claim.
    ministry = payload.get("ministry") or DEFAULT_MINISTRY
    if ministry not in MINISTRIES:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido ou expirado",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return AuthContext(username=payload.get("sub", ""), ministry=ministry)


def current_ministry(auth: AuthContext = Depends(require_auth)) -> str:
    """Slug do ministério do usuário logado — escopo de todos os dados."""
    return auth.ministry
