"""Repository for Booking data access — no business logic lives here."""
from typing import List, Optional

from sqlalchemy.orm import Session, joinedload

from app.models.models import Booking


class BookingRepository:
    """Data-access layer for Booking entities."""

    def __init__(self, db: Session) -> None:
        self._db = db

    # ------------------------------------------------------------------
    # Read helpers
    # ------------------------------------------------------------------

    def get_all(self, include_inactive: bool = False) -> List[Booking]:
        q = self._db.query(Booking).options(joinedload(Booking.room))
        if not include_inactive:
            q = q.filter(Booking.is_active == True)
        return q.order_by(Booking.booking_date, Booking.start_time).all()

    def get_by_date(
        self, booking_date: str, include_inactive: bool = False
    ) -> List[Booking]:
        q = (
            self._db.query(Booking)
            .options(joinedload(Booking.room))
            .filter(Booking.booking_date == booking_date)
        )
        if not include_inactive:
            q = q.filter(Booking.is_active == True)
        return q.order_by(Booking.start_time).all()

    def get_by_id(self, booking_id: int) -> Optional[Booking]:
        return (
            self._db.query(Booking)
            .options(joinedload(Booking.room))
            .filter(Booking.id == booking_id)
            .first()
        )

    def get_overlapping(
        self,
        room_id: int,
        booking_date: str,
        start_time: str,
        end_time: str,
        exclude_id: Optional[int] = None,
    ) -> List[Booking]:
        """
        Return active bookings for *room_id* on *booking_date* that overlap
        with the interval [start_time, end_time).

        Two intervals [a, b) and [c, d) overlap when  a < d  AND  b > c.
        """
        q = self._db.query(Booking).filter(
            Booking.room_id      == room_id,
            Booking.booking_date == booking_date,
            Booking.is_active    == True,
            Booking.start_time   <  end_time,
            Booking.end_time     >  start_time,
        )
        if exclude_id is not None:
            q = q.filter(Booking.id != exclude_id)
        return q.all()

    # ------------------------------------------------------------------
    # Write helpers
    # ------------------------------------------------------------------

    def create(self, booking: Booking) -> Booking:
        self._db.add(booking)
        self._db.commit()
        self._db.refresh(booking)
        # Reload with eager-loaded room relationship
        return self.get_by_id(booking.id)  # type: ignore[return-value]

    def delete(self, booking: Booking) -> None:
        self._db.delete(booking)
        self._db.commit()

    # ------------------------------------------------------------------
    # Scheduler helpers
    # ------------------------------------------------------------------

    def deactivate_ended_bookings(self, booking_date: str, current_time: str) -> int:
        """
        Mark bookings as inactive when their end_time has passed today.
        Returns the number of deactivated bookings.
        """
        bookings = (
            self._db.query(Booking)
            .filter(
                Booking.booking_date == booking_date,
                Booking.end_time     <= current_time,
                Booking.is_active    == True,
            )
            .all()
        )
        for b in bookings:
            b.is_active = False
        self._db.commit()
        return len(bookings)

    def deactivate_past_bookings(self, current_date: str) -> int:
        """
        Daily cleanup: mark all active bookings from days before *current_date*
        as inactive.  Records are preserved for historical reference.
        """
        bookings = (
            self._db.query(Booking)
            .filter(
                Booking.booking_date <  current_date,
                Booking.is_active    == True,
            )
            .all()
        )
        for b in bookings:
            b.is_active = False
        self._db.commit()
        return len(bookings)
