import pytest
from fastapi.testclient import TestClient

from app.api.routers.auth import get_login_guard
from app.core.config import get_settings
from app.core.ministries import LOUVOR, MIDIA
from app.main import app


@pytest.fixture
def client():
    get_login_guard().reset()
    yield TestClient(app)
    get_login_guard().reset()


def _login(client, username, password):
    return client.post("/auth/login", json={"username": username, "password": password})


def test_login_success_returns_token_and_ministry(client):
    s = get_settings()
    res = _login(client, s.admin_username, s.admin_password)
    assert res.status_code == 200
    body = res.json()
    assert body["ministry"] == MIDIA
    assert body["expires_in"] == s.jwt_expires_minutes * 60
    assert res.headers["cache-control"] == "no-store"


def test_login_username_is_case_insensitive_and_trimmed(client):
    s = get_settings()
    res = _login(client, f"  {s.louvor_username.upper()} ", s.louvor_password)
    assert res.status_code == 200
    assert res.json()["ministry"] == LOUVOR


def test_login_wrong_password_is_401_with_message(client):
    res = _login(client, get_settings().admin_username, "errada")
    assert res.status_code == 401
    assert res.json()["detail"] == "Usuário ou senha incorretos"


def test_login_non_ascii_does_not_crash(client):
    res = _login(client, "joão", "senhaçã")
    assert res.status_code == 401


def test_login_rejects_empty_fields(client):
    assert _login(client, "   ", "x").status_code == 422
    assert _login(client, "admin", "").status_code == 422


def test_login_is_locked_after_repeated_failures(client):
    s = get_settings()
    statuses = [_login(client, s.admin_username, "errada").status_code for _ in range(s.login_max_failures_per_user)]
    assert statuses[-1] == 429
    # Mesmo com a senha certa, fica bloqueado até o fim do bloqueio.
    res = _login(client, s.admin_username, s.admin_password)
    assert res.status_code == 429
    assert int(res.headers["retry-after"]) > 0


def test_me_returns_session(client):
    s = get_settings()
    token = _login(client, s.admin_username, s.admin_password).json()["access_token"]
    res = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    assert res.json()["ministry"] == MIDIA


def test_protected_route_without_token_is_401(client):
    res = client.get("/auth/me")
    assert res.status_code == 401
    assert res.headers["www-authenticate"] == "Bearer"


def test_garbage_token_is_401(client):
    res = client.get("/auth/me", headers={"Authorization": "Bearer abc.def.ghi"})
    assert res.status_code == 401


def test_token_revoked_after_password_change(client, monkeypatch):
    s = get_settings()
    token = _login(client, s.admin_username, s.admin_password).json()["access_token"]
    monkeypatch.setattr(s, "admin_password", s.admin_password + "-nova")
    res = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 401
