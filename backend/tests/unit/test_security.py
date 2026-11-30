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


def test_authenticate_handles_non_ascii_without_error():
    assert authenticate("joão", "çãé") is None


def test_authenticate_username_case_insensitive():
    settings = get_settings()
    assert authenticate(settings.admin_username.upper(), settings.admin_password) == MIDIA


def test_password_is_case_sensitive():
    settings = get_settings()
    if settings.admin_password.upper() == settings.admin_password:
        pytest.skip("Senha sem letras minúsculas neste ambiente")
    assert authenticate(settings.admin_username, settings.admin_password.upper()) is None


def test_token_without_exp_is_rejected():
    settings = get_settings()
    token = jwt.encode({"sub": "admin", "ministry": MIDIA}, settings.jwt_secret, algorithm="HS256")
    with pytest.raises(jwt.PyJWTError):
        decode_access_token(token)


def test_production_refuses_default_secrets():
    from app.core.config import Settings

    s = Settings(environment="production", admin_password="change-me", _env_file=None)
    with pytest.raises(RuntimeError):
        s.validate_security()


def test_production_accepts_strong_config():
    from app.core.config import Settings

    s = Settings(
        environment="production",
        admin_password="senha-forte-midia",
        louvor_password="senha-forte-louvor",
        jwt_secret="x" * 48,
        _env_file=None,
    )
    s.validate_security()
