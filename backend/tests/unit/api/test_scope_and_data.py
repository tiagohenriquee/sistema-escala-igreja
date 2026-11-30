"""Isolamento entre ministérios e regras que protegem os dados."""

from datetime import date

from app.core.ministries import LOUVOR, MIDIA
from app.models import AssignmentHistory, Member, Schedule, ScheduleItem, ServiceSlot
from tests.conftest import LOUVOR_USER, auth_headers


def _member(db, ministry, name="Fulano"):
    member = Member(ministry=ministry, name=name)
    db.add(member)
    db.commit()
    return member


# --- Disponibilidade ---------------------------------------------------------


def test_availability_rejects_slot_from_other_ministry(client, seeded, db):
    member = _member(db, MIDIA)
    other_slot = seeded[LOUVOR]["slot"].id
    res = client.put(
        f"/availabilities/member/{member.id}",
        json={"items": [{"slot_id": other_slot, "is_available": False}]},
        headers=auth_headers(client),
    )
    assert res.status_code == 400


def test_availability_bulk_upsert(client, seeded, db):
    member = _member(db, MIDIA)
    slot = seeded[MIDIA]["slot"].id
    headers = auth_headers(client)
    for value in (False, True):
        res = client.put(
            f"/availabilities/member/{member.id}",
            json={"items": [{"slot_id": slot, "is_available": value}]},
            headers=headers,
        )
        assert res.status_code == 204
    rows = client.get("/availabilities", headers=headers).json()
    assert [(r["slot_id"], r["is_available"]) for r in rows] == [(slot, True)]


def test_cannot_touch_member_of_other_ministry(client, seeded, db):
    member = _member(db, LOUVOR)
    res = client.get(f"/members/{member.id}", headers=auth_headers(client))
    assert res.status_code == 404


# --- Funções do integrante ---------------------------------------------------


def test_member_roles_reject_role_from_other_ministry(client, seeded, db):
    member = _member(db, MIDIA)
    headers = auth_headers(client)
    own_role = seeded[MIDIA]["role"].id
    assert client.put(f"/members/{member.id}/roles", json=[own_role], headers=headers).status_code == 204

    res = client.put(
        f"/members/{member.id}/roles",
        json=[own_role, seeded[LOUVOR]["role"].id],
        headers=headers,
    )
    assert res.status_code == 400
    # A função válida que já existia não foi apagada.
    roles = client.get(f"/members/{member.id}", headers=headers).json()["roles"]
    assert [r["id"] for r in roles] == [own_role]


# --- Escala ------------------------------------------------------------------


def _schedule(db, ministry):
    schedule = Schedule(ministry=ministry, week_start_date=date(2026, 12, 7), status="draft")
    db.add(schedule)
    db.commit()
    return schedule


def test_schedule_update_rejects_slot_or_role_from_other_ministry(client, seeded, db):
    schedule = _schedule(db, MIDIA)
    headers = auth_headers(client)
    own_slot, own_role = seeded[MIDIA]["slot"].id, seeded[MIDIA]["role"].id
    for slot_id, role_id in (
        (seeded[LOUVOR]["slot"].id, own_role),
        (own_slot, seeded[LOUVOR]["role"].id),
    ):
        res = client.put(
            f"/schedules/{schedule.id}",
            json={"items": [{"slot_id": slot_id, "role_id": role_id, "member_id": None}]},
            headers=headers,
        )
        assert res.status_code == 400, res.text


def test_schedule_records_who_edited_and_approved(client, seeded, db):
    schedule = _schedule(db, MIDIA)
    headers = auth_headers(client)
    item = {"slot_id": seeded[MIDIA]["slot"].id, "role_id": seeded[MIDIA]["role"].id, "member_id": None}
    res = client.put(f"/schedules/{schedule.id}", json={"items": [item]}, headers=headers)
    assert res.status_code == 200
    assert res.json()["updated_by_name"] == "Resp midia"
    res = client.post(f"/schedules/{schedule.id}/approve", headers=headers)
    assert res.json()["approved_by_name"] == "Resp midia"


def test_schedule_of_other_ministry_is_invisible(client, seeded, db):
    schedule = _schedule(db, MIDIA)
    res = client.get(f"/schedules/{schedule.id}", headers=auth_headers(client, LOUVOR_USER))
    assert res.status_code == 404


# --- Dias --------------------------------------------------------------------


def test_delete_unused_slot_really_deletes(client, seeded, db):
    slot_id = seeded[MIDIA]["slot"].id
    res = client.delete(f"/slots/{slot_id}", headers=auth_headers(client))
    assert res.json() == {"deleted": True, "deactivated": False}
    db.expire_all()
    assert db.get(ServiceSlot, slot_id) is None


def test_delete_used_slot_only_deactivates_and_keeps_history(client, seeded, db):
    slot, role = seeded[MIDIA]["slot"], seeded[MIDIA]["role"]
    member = _member(db, MIDIA)
    schedule = _schedule(db, MIDIA)
    db.add(ScheduleItem(schedule_id=schedule.id, slot_id=slot.id, role_id=role.id, member_id=member.id))
    db.add(
        AssignmentHistory(
            member_id=member.id, role_id=role.id, slot_id=slot.id, assigned_date=date(2026, 12, 13)
        )
    )
    db.commit()

    res = client.delete(f"/slots/{slot.id}", headers=auth_headers(client))
    assert res.json() == {"deleted": False, "deactivated": True}
    db.expire_all()
    assert db.get(ServiceSlot, slot.id).is_active is False
    assert db.query(AssignmentHistory).count() == 1
    assert db.query(ScheduleItem).count() == 1


def test_slot_rejects_role_from_other_ministry(client, seeded):
    res = client.post(
        "/slots",
        json={
            "label": "Sábado",
            "day_of_week": 5,
            "order": 9,
            "is_active": True,
            "roles": [{"role_id": seeded[LOUVOR]["role"].id, "quantity": 1}],
        },
        headers=auth_headers(client),
    )
    assert res.status_code == 400


# --- Health ------------------------------------------------------------------


def test_health_ready_checks_database(client):
    res = client.get("/health/ready")
    assert res.status_code == 200
    assert res.json()["database"] == "ok"


# --- Envio ao grupo -----------------------------------------------------------


def test_mark_sent_requires_approved_and_is_idempotent(client, seeded, db):
    schedule = _schedule(db, MIDIA)
    headers = auth_headers(client)
    assert client.post(f"/schedules/{schedule.id}/mark-sent", headers=headers).status_code == 409

    client.post(f"/schedules/{schedule.id}/approve", headers=headers)
    first = client.post(f"/schedules/{schedule.id}/mark-sent", headers=headers).json()
    assert first["status"] == "sent" and first["sent_at"]
    again = client.post(f"/schedules/{schedule.id}/mark-sent", headers=headers).json()
    assert again["sent_at"] == first["sent_at"]


def test_mark_sent_other_ministry_is_404(client, seeded, db):
    schedule = _schedule(db, MIDIA)
    res = client.post(f"/schedules/{schedule.id}/mark-sent", headers=auth_headers(client, LOUVOR_USER))
    assert res.status_code == 404
