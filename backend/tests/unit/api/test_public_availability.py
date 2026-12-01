"""Link pessoal de disponibilidade (sem login)."""

from __future__ import annotations

from app.core.ministries import LOUVOR, MIDIA
from app.models import Availability, Member, ServiceSlot
from tests.conftest import LOUVOR_USER, auth_headers


def _member(db, ministry=MIDIA, **kw) -> Member:
    member = Member(ministry=ministry, name=kw.pop("name", "Ana Souza"), **kw)
    db.add(member)
    db.commit()
    return member


def _link(client, member_id, user=None):
    headers = auth_headers(client, user) if user else auth_headers(client)
    return client.post(f"/members/{member_id}/availability-link", headers=headers)


def test_gerar_link_e_ver_dias(client, db, seeded):
    member = _member(db)
    res = _link(client, member.id)
    assert res.status_code == 200
    token = res.json()["token"]
    assert len(token) >= 40

    page = client.get(f"/public/availability/{token}")
    assert page.status_code == 200
    body = page.json()
    assert body["member_name"] == "Ana Souza"
    assert body["ministry_label"] == "Mídia"
    # Sem nada salvo: disponível em todos os dias (mesma regra da geração).
    assert [s["is_available"] for s in body["slots"]] == [True]
    assert page.headers["cache-control"] == "no-store"
    # Não vaza nada além do necessário.
    assert set(body) == {"member_name", "ministry_label", "team_label", "updated_at", "slots"}


def test_salvar_pelo_link_grava_todos_os_dias(client, db, seeded):
    extra = ServiceSlot(ministry=MIDIA, code="QUARTA", label="Quarta", day_of_week=2, order=2)
    db.add(extra)
    member = _member(db)
    token = _link(client, member.id).json()["token"]
    domingo = seeded[MIDIA]["slot"].id

    # Só manda o domingo: a quarta que não veio fica como indisponível.
    res = client.put(
        f"/public/availability/{token}", json={"items": [{"slot_id": domingo, "is_available": True}]}
    )
    assert res.status_code == 204

    saved = {a.slot_id: a.is_available for a in db.query(Availability).filter_by(member_id=member.id)}
    assert saved == {domingo: True, extra.id: False}
    body = client.get(f"/public/availability/{token}").json()
    assert body["updated_at"] is not None
    assert {s["id"]: s["is_available"] for s in body["slots"]} == saved


def test_nao_aceita_dia_de_outro_ministerio(client, db, seeded):
    member = _member(db)
    token = _link(client, member.id).json()["token"]
    outro = seeded[LOUVOR]["slot"].id
    res = client.put(
        f"/public/availability/{token}", json={"items": [{"slot_id": outro, "is_available": True}]}
    )
    assert res.status_code == 400


def test_novo_link_invalida_o_antigo_e_revogar_desativa(client, db, seeded):
    member = _member(db)
    old = _link(client, member.id).json()["token"]
    new = _link(client, member.id).json()["token"]
    assert old != new
    assert client.get(f"/public/availability/{old}").status_code == 404
    assert client.get(f"/public/availability/{new}").status_code == 200

    res = client.delete(f"/members/{member.id}/availability-link", headers=auth_headers(client))
    assert res.status_code == 204
    assert client.get(f"/public/availability/{new}").status_code == 404


def test_integrante_inativo_e_token_invalido(client, db, seeded):
    member = _member(db)
    token = _link(client, member.id).json()["token"]
    member.is_active = False
    db.commit()
    assert client.get(f"/public/availability/{token}").status_code == 404
    assert client.get("/public/availability/curto").status_code == 404
    assert client.get("/public/availability/" + "x" * 43).status_code == 404


def test_outro_ministerio_nao_gera_link_de_quem_nao_e_seu(client, db, seeded):
    member = _member(db)
    res = _link(client, member.id, user=LOUVOR_USER)
    assert res.status_code == 404


def test_token_aparece_para_o_responsavel(client, db, seeded):
    member = _member(db)
    token = _link(client, member.id).json()["token"]
    members = client.get("/members", headers=auth_headers(client)).json()
    assert members[0]["availability_token"] == token
