import jwt
import pytest

from app.core.config import get_settings
from app.core.ministries import LOUVOR, MIDIA
from app.core.security import (
    authenticate,
    create_access_token,
    decode_access_token,
)


def test_authenticate_returns_ministry_for_each_account():
    settings = get_settings()
    assert authenticate(settings.admin_username, settings.admin_password) == MIDIA
    assert authenticate(settings.louvor_username, settings.louvor_password) == LOUVOR


def test_authenticate_rejects_wrong_credentials():
    settings = get_settings()
    assert authenticate(settings.admin_username, "definitely-wrong") is None
    assert authenticate("intruder", settings.admin_password) is None


def test_authenticate_does_not_mix_accounts():
    """A senha do louvor não pode abrir a conta da mídia (e vice-versa)."""
    settings = get_settings()
    if settings.admin_password == settings.louvor_password:
        pytest.skip("As duas contas estão com a mesma senha neste ambiente")
    assert authenticate(settings.admin_username, settings.louvor_password) is None
    assert authenticate(settings.louvor_username, settings.admin_password) is None


def test_token_roundtrip():
    token = create_access_token("admin", ministry=MIDIA)
    payload = decode_access_token(token)
    assert payload["sub"] == "admin"
    assert payload["ministry"] == MIDIA
    assert "exp" in payload


def test_token_carries_ministry():
    payload = decode_access_token(create_access_token("louvor", ministry=LOUVOR))
    assert payload["ministry"] == LOUVOR


def test_token_with_wrong_secret_is_rejected():
    token = create_access_token("admin")
    with pytest.raises(jwt.PyJWTError):
        jwt.decode(token, "another-secret", algorithms=["HS256"])
