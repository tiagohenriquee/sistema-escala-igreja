from __future__ import annotations

import hashlib
import hmac
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import jwt

from app.core.config import get_settings
from app.core.ministries import LOUVOR, MIDIA

# Claims obrigatórias em todo token aceito pela API.
_REQUIRED_CLAIMS = ["exp", "iat", "sub"]


@dataclass(frozen=True)
class Account:
    ministry: str
    username: str
    password: str


def _accounts() -> tuple[Account, ...]:
    settings = get_settings()
    return (
        Account(MIDIA, settings.admin_username, settings.admin_password),
        Account(LOUVOR, settings.louvor_username, settings.louvor_password),
    )


def normalize_username(username: str) -> str:
    """Usuário não diferencia maiúsculas nem espaços nas pontas.

    Teclados de celular costumam capitalizar a primeira letra ("Admin") — isso
    não deve impedir o login.
    """
    return username.strip().casefold()


def _equals(a: str, b: str) -> bool:
    # compare_digest com ``str`` só aceita ASCII (TypeError em "é", por ex.);
    # comparando bytes funciona com qualquer caractere e continua em tempo constante.
    return hmac.compare_digest(a.encode("utf-8"), b.encode("utf-8"))


def authenticate(username: str, password: str) -> str | None:
    """Devolve o slug do ministério dono das credenciais, ou None se não bater."""
    wanted_user = normalize_username(username)
    matched: str | None = None
    for account in _accounts():
        # Percorre todas as contas e avalia usuário e senha sempre, para não vazar
        # por tempo de resposta qual conta existe ou qual campo está errado.
        user_ok = _equals(wanted_user, normalize_username(account.username))
        pass_ok = _equals(password, account.password)
        if user_ok and pass_ok:
            matched = account.ministry
    return matched


def credentials_version(ministry: str) -> str:
    """Impressão digital das credenciais atuais do ministério.

    Vai no token: ao trocar a senha (ou o usuário) da conta, todos os tokens
    emitidos antes deixam de valer, sem precisar trocar o JWT_SECRET.
    """
    settings = get_settings()
    account = next((a for a in _accounts() if a.ministry == ministry), None)
    material = f"{ministry}:{account.username if account else ''}:{account.password if account else ''}"
    digest = hmac.new(settings.jwt_secret.encode("utf-8"), material.encode("utf-8"), hashlib.sha256)
    return digest.hexdigest()[:16]


def create_access_token(subject: str, ministry: str = MIDIA) -> str:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    payload = {
        "sub": subject,
        "ministry": ministry,
        "cv": credentials_version(ministry),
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
