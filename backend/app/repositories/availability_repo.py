from __future__ import annotations

from sqlalchemy import select

from app.models import Availability, Member
from app.repositories.base import BaseRepository


class AvailabilityRepository(BaseRepository):
    def list(self) -> list[Availability]:
        stmt = (
            select(Availability)
            .join(Member, Availability.member_id == Member.id)
            .where(Member.ministry == self.ministry)
        )
        return list(self.db.scalars(stmt))

    def list_by_member(self, member_id: int) -> list[Availability]:
        stmt = select(Availability).where(Availability.member_id == member_id)
        return list(self.db.scalars(stmt))

    def upsert(self, member_id: int, slot_id: int, is_available: bool) -> Availability:
        stmt = select(Availability).where(
            Availability.member_id == member_id,
            Availability.slot_id == slot_id,
        )
        availability = self.db.scalars(stmt).first()
        if availability is None:
            availability = Availability(member_id=member_id, slot_id=slot_id, is_available=is_available)
            self.db.add(availability)
        else:
            availability.is_available = is_available
            self.db.add(availability)
        self.db.flush()
        return availability

    def upsert_many(self, member_id: int, values: dict[int, bool]) -> None:
        """Grava várias disponibilidades do integrante com uma única consulta."""
        if not values:
            return
        existing = {
            a.slot_id: a
            for a in self.db.scalars(
                select(Availability).where(
                    Availability.member_id == member_id,
                    Availability.slot_id.in_(values.keys()),
                )
            )
        }
        for slot_id, is_available in values.items():
            availability = existing.get(slot_id)
            if availability is None:
                self.db.add(Availability(member_id=member_id, slot_id=slot_id, is_available=is_available))
            else:
                availability.is_available = is_available
        self.db.flush()
