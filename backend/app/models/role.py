from __future__ import annotations

from sqlalchemy import String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.ministries import DEFAULT_MINISTRY
from app.db.base import Base
from app.models.base import IdMixin, TimestampMixin


class Role(Base, IdMixin, TimestampMixin):
    __tablename__ = "roles"
    # O nome é único dentro do ministério — "Vocalista" do louvor não conflita
    # com nada da mídia.
    __table_args__ = (UniqueConstraint("ministry", "name", name="uq_role_ministry_name"),)

    ministry: Mapped[str] = mapped_column(
        String(20), nullable=False, default=DEFAULT_MINISTRY, index=True
    )
    name: Mapped[str] = mapped_column(String(80), nullable=False)

    members: Mapped[list["MemberRole"]] = relationship(back_populates="role", cascade="all, delete-orphan")
    slot_roles: Mapped[list["SlotRole"]] = relationship(back_populates="role", cascade="all, delete-orphan")
    schedule_items: Mapped[list["ScheduleItem"]] = relationship(back_populates="role")
    assignment_history: Mapped[list["AssignmentHistory"]] = relationship(back_populates="role")
