"""Senhas, autenticação e tokens.

Senhas são guardadas com scrypt (biblioteca padrão do Python), no formato
``scrypt$n$r$p$salt_b64$hash_b64`` — os parâmetros vão junto para poderem
evoluir sem quebrar senhas antigas.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

import jwt
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models import User

# Claims obrigatórias em todo token aceito pela API.
_REQUIRED_CLAIMS = ["exp", "iat", "sub", "tv"]

_SCRYPT_N = 2**14
_SCRYPT_R = 8
_SCRYPT_P = 1
_SCRYPT_DKLEN = 32

MIN_PASSWORD_LENGTH = 8

# Hash calculado uma vez para gastar o mesmo tempo quando o usuário não existe
# (não revela, pelo tempo de resposta, quais usuários existem).
_DUMMY_HASH: str | None = None


def normalize_username(username: str) -> str:
    """Usuário não diferencia maiúsculas nem espaços nas pontas.

    Teclados de celular costumam capitalizar a primeira letra ("Admin") — isso
    não deve impedir o login.
    """
    return username.strip().casefold()


def _b64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=_SCRYPT_N,
        r=_SCRYPT_R,
        p=_SCRYPT_P,
        dklen=_SCRYPT_DKLEN,
    )
    return f"scrypt${_SCRYPT_N}${_SCRYPT_R}${_SCRYPT_P}${_b64(salt)}${_b64(digest)}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        scheme, n, r, p, salt_b64, hash_b64 = stored_hash.split("$")
        if scheme != "scrypt":
            return False
        expected = base64.b64decode(hash_b64)
        digest = hashlib.scrypt(
            password.encode("utf-8"),
            salt=base64.b64decode(salt_b64),
            n=int(n),
            r=int(r),
            p=int(p),
            dklen=len(expected),
        )
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(digest, expected)


def password_problem(password: str) -> str | None:
    """Motivo pelo qual a senha é fraca demais (None = aceitável)."""
    if len(password) < MIN_PASSWORD_LENGTH:
        return f"A senha precisa ter pelo menos {MIN_PASSWORD_LENGTH} caracteres"
    if password.strip() != password or not password.strip():
        return "A senha não pode começar ou terminar com espaço"
    if password.casefold() in {"change-me", "12345678", "password", "senha123", "admin123"}:
        return "Escolha uma senha menos óbvia"
    return None


def _burn_time(password: str) -> None:
    global _DUMMY_HASH
    if _DUMMY_HASH is None:
        _DUMMY_HASH = hash_password(secrets.token_urlsafe(16))
    verify_password(password, _DUMMY_HASH)


def authenticate(db: Session, username: str, password: str) -> User | None:
    """Devolve o usuário ativo dono das credenciais, ou None."""
    user = db.scalars(select(User).where(User.username == normalize_username(username))).first()
    if user is None:
        _burn_time(password)
        return None
    if not verify_password(password, user.password_hash):
        return None
    if not user.is_active:
        return None
    return user


def create_access_token(user: User) -> str:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user.id),
        "ministry": user.ministry,
        "tv": user.token_version,
        "iat": now,
        "exp": now + timedelta(minutes=settings.jwt_expires_minutes),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict:
    settings = get_settings()
    return jwt.decode(
        token,
        settings.jwt_secret,
        algorithms=[settings.jwt_algorithm],
        options={"require": _REQUIRED_CLAIMS},
        leeway=10,
    )
