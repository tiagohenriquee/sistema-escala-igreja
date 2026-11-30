import jwt
import pytest

from app.core.config import Settings, get_settings
from app.core.ministries import MIDIA
from app.core.security import (
    authenticate,
    create_access_token,
    decode_access_token,
    hash_password,
    password_problem,
    verify_password,
)
from tests.conftest import MIDIA_USER


def test_hash_and_verify_password():
    stored = hash_password("minha-senha")
    assert stored.startswith("scrypt$")
    assert "minha-senha" not in stored
    assert verify_password("minha-senha", stored)
    assert not verify_password("outra-senha", stored)


def test_same_password_gets_different_hashes():
    assert hash_password("x" * 10) != hash_password("x" * 10)


def test_verify_password_handles_garbage_hash():
    assert not verify_password("x", "nao-e-um-hash")


def test_verify_password_non_ascii():
    assert verify_password("çãé-senha", hash_password("çãé-senha"))


def test_password_problem():
    assert password_problem("curta") is not None
    assert password_problem("change-me") is not None
    assert password_problem("uma senha boa") is None


def test_authenticate_returns_user(db, seeded):
    user = authenticate(db, *MIDIA_USER)
    assert user is not None and user.ministry == MIDIA


def test_authenticate_username_case_insensitive(db, seeded):
    assert authenticate(db, MIDIA_USER[0].upper(), MIDIA_USER[1]) is not None


def test_authenticate_rejects_wrong_or_unknown(db, seeded):
    assert authenticate(db, MIDIA_USER[0], "errada") is None
    assert authenticate(db, "ninguem", MIDIA_USER[1]) is None
    assert authenticate(db, MIDIA_USER[0], MIDIA_USER[1].upper()) is None


def test_token_roundtrip(seeded):
    user = seeded[MIDIA]["user"]
    payload = decode_access_token(create_access_token(user))
    assert payload["sub"] == str(user.id)
    assert payload["ministry"] == MIDIA
    assert payload["tv"] == user.token_version


def test_token_without_required_claims_is_rejected():
    token = jwt.encode({"sub": "1", "ministry": MIDIA}, get_settings().jwt_secret, algorithm="HS256")
    with pytest.raises(jwt.PyJWTError):
        decode_access_token(token)


def test_token_with_wrong_secret_is_rejected(seeded):
    token = create_access_token(seeded[MIDIA]["user"])
    with pytest.raises(jwt.PyJWTError):
        jwt.decode(token, "another-secret", algorithms=["HS256"])


def test_production_refuses_default_jwt_secret():
    s = Settings(environment="production", jwt_secret="change-me-in-production", _env_file=None)
    with pytest.raises(RuntimeError):
        s.validate_security()


def test_production_accepts_strong_secret():
    Settings(environment="production", jwt_secret="x" * 48, _env_file=None).validate_security()
