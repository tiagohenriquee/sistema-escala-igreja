from app.core.config import get_settings
from app.core.ministries import LOUVOR, MIDIA
from tests.conftest import LOUVOR_USER, MIDIA_USER, auth_headers, login


def test_login_success_returns_token_and_user(client, seeded):
    res = login(client, *MIDIA_USER)
    assert res.status_code == 200
    body = res.json()
    assert body["ministry"] == MIDIA
    assert body["name"] == "Resp midia"
    assert body["expires_in"] == get_settings().jwt_expires_minutes * 60
    assert res.headers["cache-control"] == "no-store"


def test_login_username_is_case_insensitive_and_trimmed(client, seeded):
    res = login(client, "  LOUVOR.Teste ", LOUVOR_USER[1])
    assert res.status_code == 200
    assert res.json()["ministry"] == LOUVOR


def test_login_wrong_password_is_401_with_message(client, seeded):
    res = login(client, MIDIA_USER[0], "errada")
    assert res.status_code == 401
    assert res.json()["detail"] == "Usuário ou senha incorretos"


def test_login_unknown_user_is_401(client, seeded):
    assert login(client, "ninguem", "qualquer-coisa").status_code == 401


def test_login_non_ascii_does_not_crash(client, seeded):
    assert login(client, "joão", "senhaçã").status_code == 401


def test_login_rejects_empty_fields(client, seeded):
    assert login(client, "   ", "x").status_code == 422
    assert login(client, "admin", "").status_code == 422


def test_login_is_locked_after_repeated_failures(client, seeded):
    limit = get_settings().login_max_failures_per_user
    statuses = [login(client, MIDIA_USER[0], "errada").status_code for _ in range(limit)]
    assert statuses[-1] == 429
    res = login(client, *MIDIA_USER)  # mesmo com a senha certa
    assert res.status_code == 429
    assert int(res.headers["retry-after"]) > 0


def test_inactive_user_cannot_login(client, seeded, db):
    seeded[MIDIA]["user"].is_active = False
    db.commit()
    assert login(client, *MIDIA_USER).status_code == 401


def test_me_returns_session(client, seeded):
    res = client.get("/auth/me", headers=auth_headers(client))
    assert res.status_code == 200
    assert res.json()["ministry"] == MIDIA
    assert res.json()["username"] == MIDIA_USER[0]


def test_protected_route_without_token_is_401(client, seeded):
    res = client.get("/members")
    assert res.status_code == 401
    assert res.headers["www-authenticate"] == "Bearer"


def test_garbage_token_is_401(client, seeded):
    assert client.get("/auth/me", headers={"Authorization": "Bearer abc.def.ghi"}).status_code == 401


def test_change_password_revokes_old_token_and_returns_new(client, seeded):
    old = auth_headers(client)
    res = client.post(
        "/auth/change-password",
        json={"current_password": MIDIA_USER[1], "new_password": "nova-senha-forte"},
        headers=old,
    )
    assert res.status_code == 200
    new = {"Authorization": f"Bearer {res.json()['access_token']}"}
    assert client.get("/auth/me", headers=old).status_code == 401
    assert client.get("/auth/me", headers=new).status_code == 200
    assert login(client, MIDIA_USER[0], "nova-senha-forte").status_code == 200
    assert login(client, *MIDIA_USER).status_code == 401


def test_change_password_validates(client, seeded):
    headers = auth_headers(client)
    wrong = client.post(
        "/auth/change-password",
        json={"current_password": "errada", "new_password": "nova-senha-forte"},
        headers=headers,
    )
    assert wrong.status_code == 400
    weak = client.post(
        "/auth/change-password",
        json={"current_password": MIDIA_USER[1], "new_password": "curta"},
        headers=headers,
    )
    assert weak.status_code == 400


def test_logout_all_revokes_tokens(client, seeded):
    headers = auth_headers(client)
    assert client.post("/auth/logout-all", headers=headers).status_code == 204
    assert client.get("/auth/me", headers=headers).status_code == 401
