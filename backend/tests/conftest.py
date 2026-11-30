"""Fixtures compartilhadas: banco SQLite em memória + cliente HTTP da API.

Cada teste recebe um banco novo, com dois ministérios populados (mídia e
louvor), um usuário em cada e um cliente já autenticado.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.deps import get_db_session
from app.api.routers.auth import get_login_guard
from app.core.ministries import LOUVOR, MIDIA
from app.core.security import hash_password
from app.db.base import Base
from app.main import app
from app.models import Role, ServiceSlot, User

MIDIA_USER = ("midia.teste", "senha-midia-123")
LOUVOR_USER = ("louvor.teste", "senha-louvor-123")


@pytest.fixture
def db_engine():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    # SQLite só respeita ON DELETE CASCADE / SET NULL com foreign_keys ligado.
    @event.listens_for(engine, "connect")
    def _fk_on(dbapi_conn, _record):  # pragma: no cover - infra
        dbapi_conn.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def db(db_engine) -> Session:
    SessionTest = sessionmaker(bind=db_engine, autoflush=False, autocommit=False)
    session = SessionTest()
    yield session
    session.close()


@pytest.fixture
def seeded(db):
    """Usuários, funções e dias dos dois ministérios."""
    data = {}
    for ministry, (username, password) in ((MIDIA, MIDIA_USER), (LOUVOR, LOUVOR_USER)):
        user = User(
            ministry=ministry,
            username=username,
            name=f"Resp {ministry}",
            password_hash=hash_password(password),
        )
        role = Role(ministry=ministry, name=f"Função {ministry}")
        slot = ServiceSlot(ministry=ministry, code="DOMINGO", label="Domingo", day_of_week=6, order=1)
        db.add_all([user, role, slot])
        db.flush()
        data[ministry] = {"user": user, "role": role, "slot": slot}
    db.commit()
    return data


@pytest.fixture
def client(db_engine):
    SessionTest = sessionmaker(bind=db_engine, autoflush=False, autocommit=False)

    def _override():
        session = SessionTest()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db_session] = _override
    get_login_guard().reset()
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    get_login_guard().reset()


def login(client: TestClient, username: str, password: str):
    return client.post("/auth/login", json={"username": username, "password": password})


def auth_headers(client: TestClient, user=MIDIA_USER) -> dict[str, str]:
    res = login(client, *user)
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['access_token']}"}
