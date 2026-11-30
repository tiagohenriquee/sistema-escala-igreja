from app.core.ministries import MIDIA
from app.db.seed import bootstrap_users
from app.models import User
from tests.conftest import LOUVOR_USER, MIDIA_USER, auth_headers, login


def test_list_users_only_own_ministry(client, seeded):
    users = client.get("/users", headers=auth_headers(client)).json()
    assert [u["username"] for u in users] == [MIDIA_USER[0]]
    assert "password_hash" not in users[0]


def test_create_user_and_login(client, seeded):
    headers = auth_headers(client)
    res = client.post(
        "/users",
        json={"username": "Maria.Silva", "name": "Maria", "password": "senha-da-maria"},
        headers=headers,
    )
    assert res.status_code == 201
    assert res.json()["username"] == "maria.silva"
    body = login(client, "maria.silva", "senha-da-maria").json()
    assert body["ministry"] == MIDIA


def test_create_user_rejects_duplicates_and_weak_passwords(client, seeded):
    headers = auth_headers(client)
    dup = client.post(
        "/users",
        json={"username": LOUVOR_USER[0].upper(), "name": "X", "password": "senha-boa-123"},
        headers=headers,
    )
    assert dup.status_code == 409
    weak = client.post("/users", json={"username": "novo", "name": "X", "password": "123"}, headers=headers)
    assert weak.status_code == 400


def test_deactivate_user_revokes_sessions(client, seeded):
    headers = auth_headers(client)
    created = client.post(
        "/users", json={"username": "joao", "name": "João", "password": "senha-do-joao"}, headers=headers
    ).json()
    joao_headers = auth_headers(client, ("joao", "senha-do-joao"))
    res = client.patch(f"/users/{created['id']}", json={"is_active": False}, headers=headers)
    assert res.status_code == 200
    assert client.get("/auth/me", headers=joao_headers).status_code == 401
    assert login(client, "joao", "senha-do-joao").status_code == 401


def test_cannot_deactivate_self(client, seeded):
    headers = auth_headers(client)
    me = client.get("/auth/me", headers=headers).json()
    res = client.patch(f"/users/{me['user_id']}", json={"is_active": False}, headers=headers)
    assert res.status_code == 400


def test_cannot_edit_user_of_other_ministry(client, seeded):
    other_id = seeded["louvor"]["user"].id
    res = client.patch(f"/users/{other_id}", json={"name": "Hack"}, headers=auth_headers(client))
    assert res.status_code == 404


def test_reset_other_user_password(client, seeded):
    headers = auth_headers(client)
    created = client.post(
        "/users", json={"username": "ana", "name": "Ana", "password": "senha-da-ana"}, headers=headers
    ).json()
    res = client.patch(f"/users/{created['id']}", json={"password": "outra-senha-ana"}, headers=headers)
    assert res.status_code == 200
    assert login(client, "ana", "outra-senha-ana").status_code == 200


def test_bootstrap_creates_first_user_once(db, monkeypatch):
    from app.core.config import get_settings

    settings = get_settings()
    monkeypatch.setattr(settings, "admin_username", "Admin")
    monkeypatch.setattr(settings, "admin_password", "senha-inicial-1")
    monkeypatch.setattr(settings, "louvor_username", "louvor")
    monkeypatch.setattr(settings, "louvor_password", "senha-inicial-2")
    bootstrap_users(db)
    bootstrap_users(db)  # idempotente
    db.commit()
    users = db.query(User).order_by(User.ministry).all()
    assert [(u.ministry, u.username) for u in users] == [("louvor", "louvor"), ("midia", "admin")]
