from __future__ import annotations

from datetime import datetime, date
from enum import Enum as PyEnum

from sqlalchemy import Date, DateTime, Enum, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.ministries import DEFAULT_MINISTRY
from app.db.base import Base
from app.models.base import IdMixin


class ScheduleStatus(str, PyEnum):
    DRAFT = "draft"
    APPROVED = "approved"
    SENT = "sent"


class Schedule(Base, IdMixin):
    __tablename__ = "schedules"

    ministry: Mapped[str] = mapped_column(
        String(20), nullable=False, default=DEFAULT_MINISTRY, index=True
    )
    week_start_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(
        Enum(
            ScheduleStatus,
            name="schedule_status",
            # Store the enum *values* ("draft"/"approved"/"sent") instead of the
            # default member names ("DRAFT"/...), matching the migration and the API/UI.
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        nullable=False,
        default=ScheduleStatus.DRAFT,
    )
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Quem gerou, editou por último e aprovou (NULL em escalas antigas).
    created_by_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    updated_by_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    approved_by_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    created_by: Mapped["User | None"] = relationship(foreign_keys=[created_by_id], lazy="joined")
    updated_by: Mapped["User | None"] = relationship(foreign_keys=[updated_by_id], lazy="joined")
    approved_by: Mapped["User | None"] = relationship(foreign_keys=[approved_by_id], lazy="joined")

    items: Mapped[list["ScheduleItem"]] = relationship(back_populates="schedule", cascade="all, delete-orphan")

    # Nomes para a API (None em escalas antigas ou se o usuário foi removido).
    @property
    def created_by_name(self) -> str | None:
        return self.created_by.name if self.created_by else None

    @property
    def updated_by_name(self) -> str | None:
        return self.updated_by.name if self.updated_by else None

    @property
    def approved_by_name(self) -> str | None:
        return self.approved_by.name if self.approved_by else None
