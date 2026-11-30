from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, DateTime, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models.base import IdMixin, TimestampMixin


class User(Base, IdMixin, TimestampMixin):
    """Responsável que acessa o painel de um ministério.

    Cada pessoa tem o seu login — assim dá para saber quem gerou, editou ou
    aprovou cada escala, e trocar a senha sem mexer no servidor.
    """

    __tablename__ = "users"
    __table_args__ = (UniqueConstraint("username", name="uq_users_username"),)

    ministry: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    # Sempre salvo normalizado (sem espaços nas pontas, minúsculo) — é único no sistema.
    username: Mapped[str] = mapped_column(String(128), nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    # Incrementado ao trocar a senha ou "sair de todos os dispositivos":
    # tokens com versão antiga deixam de valer.
    token_version: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
