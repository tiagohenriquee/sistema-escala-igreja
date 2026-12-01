from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, DateTime, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.ministries import DEFAULT_MINISTRY
from app.db.base import Base
from app.models.base import IdMixin, TimestampMixin


class Member(Base, IdMixin, TimestampMixin):
    __tablename__ = "members"

    ministry: Mapped[str] = mapped_column(
        String(20), nullable=False, default=DEFAULT_MINISTRY, index=True
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    phone: Mapped[str] = mapped_column(String(30), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Link pessoal para o integrante marcar a própria disponibilidade, sem login.
    # Aleatório (256 bits); gerar de novo invalida o anterior; None = desativado.
    availability_token: Mapped[str | None] = mapped_column(
        String(64), nullable=True, unique=True, index=True
    )
    # Última vez que o próprio integrante salvou pelo link.
    availability_self_updated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    # Última vez que o responsável enviou/copiou o link pedindo a disponibilidade.
    # Se for depois de availability_self_updated_at, o integrante ainda não respondeu.
    availability_requested_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    roles: Mapped[list["MemberRole"]] = relationship(back_populates="member", cascade="all, delete-orphan")
    availabilities: Mapped[list["Availability"]] = relationship(
        back_populates="member", cascade="all, delete-orphan"
    )
    constraints: Mapped["MemberConstraints"] = relationship(
        back_populates="member", uselist=False, cascade="all, delete-orphan"
    )
    schedule_items: Mapped[list["ScheduleItem"]] = relationship(back_populates="member")
    assignment_history: Mapped[list["AssignmentHistory"]] = relationship(back_populates="member")
