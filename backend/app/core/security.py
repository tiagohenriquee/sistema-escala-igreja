from __future__ import annotations

import hmac
from datetime import datetime, timedelta, timezone

import jwt

from app.core.config import get_settings
from app.core.ministries import LOUVOR, MIDIA


def authenticate(username: str, password: str) -> str | None:
    """Devolve o slug do ministério dono das credenciais, ou None se não bater."""
    settings = get_settings()
    accounts = (
        (MIDIA, settings.admin_username, settings.admin_password),
        (LOUVOR, settings.louvor_username, settings.louvor_password),
    )

    matched: str | None = None
    for ministry, expected_user, expected_password in accounts:
        # Constant-time comparison to avoid leaking timing information; percorre
        # todas as contas para não vazar qual delas existe.
        user_ok = hmac.compare_digest(username, expected_user)
        pass_ok = hmac.compare_digest(password, expected_password)
        if user_ok and pass_ok:
            matched = ministry
    return matched


def create_access_token(subject: str, ministry: str = MIDIA) -> str:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    payload = {
        "sub": subject,
        "ministry": ministry,
        "iat": now,
        "exp": now + timedelta(minutes=settings.jwt_expires_minutes),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict:
    settings = get_settings()
    return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
