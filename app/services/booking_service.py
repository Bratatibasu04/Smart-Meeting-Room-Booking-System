"""
Business-logic layer for the Meeting Room Booking System.

All validation, conflict detection, and orchestration are centralised here.
Repositories are used exclusively for data access; this layer has no direct
SQLAlchemy calls.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import List, Optional

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.models import Booking
from app.repositories.booking_repository import BookingRepository
from app.repositories.room_repository import RoomRepository
from app.schemas.schemas import (
    BookingCreateSchema,
    BookingResponseSchema,
    RoomSchema,
    RoomStatusSchema,
)
from app.utils.helpers import parse_date, parse_time


# ---------------------------------------------------------------------------
# Custom exception
# ---------------------------------------------------------------------------

class BookingServiceError(Exception):
    """Raised for any business-rule violation."""


# ---------------------------------------------------------------------------
# Service
# ---------------------------------------------------------------------------

class BookingService:
    """
    Orchestrates all booking operations following the Service Layer pattern.

    Depends on:
      • RoomRepository    — read-only room lookups
      • BookingRepository — CRUD for bookings + scheduler helpers
    """

    def __init__(self, db: Session) -> None:
        self._room_repo    = RoomRepository(db)
        self._booking_repo = BookingRepository(db)

    # ------------------------------------------------------------------ #
    #  Rooms                                                               #
    # ------------------------------------------------------------------ #

    def get_all_rooms(self) -> List[RoomSchema]:
        return [RoomSchema.model_validate(r) for r in self._room_repo.get_all()]

    def get_rooms_with_status(
        self,
        query_date:  Optional[str] = None,
        query_start: Optional[str] = None,
        query_end:   Optional[str] = None,
    ) -> List[RoomStatusSchema]:
        """
        Return all rooms with their availability for the current moment
        (default) or for the supplied date/time window.
        """
        now         = datetime.now()
        check_date  = query_date  or date.today().isoformat()
        check_start = query_start or now.strftime("%H:%M")
        # Use a 1-minute window for "right now" detection
        check_end   = query_end   or (now + timedelta(minutes=1)).strftime("%H:%M")

        rooms  = self._room_repo.get_all()
        result = []
        for room in rooms:
            overlapping = self._booking_repo.get_overlapping(
                room.id, check_date, check_start, check_end
            )
            current_booking = self._first_booking_detail(overlapping)
            result.append(
                RoomStatusSchema(
                    id=room.id,
                    name=room.name,
                    capacity=room.capacity,
                    description=room.description,
                    icon=room.icon,
                    is_available=len(overlapping) == 0,
                    current_booking=current_booking,
                )
            )
        return result

    def get_available_rooms(
        self,
        booking_date:   str,
        start_time:     str,
        end_time:       str,
        attendees_count: int = 1,
    ) -> List[RoomStatusSchema]:
        """
        Return all rooms annotated with whether they are available for the
        requested date/time range and can accommodate the attendee count.
        """
        self._validate_date(booking_date)
        self._validate_time_range(start_time, end_time)

        rooms  = self._room_repo.get_all()
        result = []
        for room in rooms:
            overlapping = self._booking_repo.get_overlapping(
                room.id, booking_date, start_time, end_time
            )
            has_capacity = room.capacity >= attendees_count
            is_available = (len(overlapping) == 0) and has_capacity
            current_booking = self._first_booking_detail(overlapping)

            result.append(
                RoomStatusSchema(
                    id=room.id,
                    name=room.name,
                    capacity=room.capacity,
                    description=room.description,
                    icon=room.icon,
                    is_available=is_available,
                    current_booking=current_booking,
                )
            )
        return result

    # ------------------------------------------------------------------ #
    #  Bookings                                                            #
    # ------------------------------------------------------------------ #

    def create_booking(self, data: BookingCreateSchema) -> BookingResponseSchema:
        """
        Validate and persist a new booking.

        Raises BookingServiceError for any rule violation so the API layer
        can return a structured 400 response.
        """
        # 1. Date must be today or in the future
        self._validate_date(data.booking_date)

        # 2. Start time < end time
        self._validate_time_range(data.start_time, data.end_time)

        # 3. Within office hours (09:00 – 18:00)
        self._validate_office_hours(data.start_time, data.end_time)

        # 4. Room must exist
        room = self._room_repo.get_by_id(data.room_id)
        if room is None:
            raise BookingServiceError(
                f"Room with ID {data.room_id} does not exist."
            )

        # 5. Capacity check
        if data.attendees_count > room.capacity:
            raise BookingServiceError(
                f"'{room.name}' holds up to {room.capacity} people, "
                f"but {data.attendees_count} attendees were requested."
            )

        # 6. Overlap / double-booking check
        overlapping = self._booking_repo.get_overlapping(
            data.room_id, data.booking_date, data.start_time, data.end_time
        )
        if overlapping:
            existing = overlapping[0]
            raise BookingServiceError(
                f"'{room.name}' is already booked from {existing.start_time} "
                f"to {existing.end_time} ('{existing.title}'). "
                "Please choose a different time slot."
            )

        # 7. Persist
        booking = Booking(
            room_id=data.room_id,
            title=data.title.strip(),
            organizer=data.organizer.strip(),
            attendees_count=data.attendees_count,
            booking_date=data.booking_date,
            start_time=data.start_time,
            end_time=data.end_time,
            is_active=True,
        )
        created = self._booking_repo.create(booking)
        return self._to_response(created)

    def get_bookings(
        self,
        booking_date:    Optional[str]  = None,
        room_id:         Optional[int]  = None,
        include_inactive: bool          = False,
    ) -> List[BookingResponseSchema]:
        if booking_date:
            bookings = self._booking_repo.get_by_date(booking_date, include_inactive)
        else:
            bookings = self._booking_repo.get_all(include_inactive)

        if room_id is not None:
            bookings = [b for b in bookings if b.room_id == room_id]

        return [self._to_response(b) for b in bookings]

    def delete_booking(self, booking_id: int) -> dict:
        booking = self._booking_repo.get_by_id(booking_id)
        if booking is None:
            raise BookingServiceError(
                f"Booking with ID {booking_id} was not found."
            )
        room_name = booking.room.name if booking.room else f"Room {booking.room_id}"
        title     = booking.title
        self._booking_repo.delete(booking)
        return {
            "message":    f"Booking '{title}' in {room_name} has been cancelled.",
            "booking_id": booking_id,
        }

    # ------------------------------------------------------------------ #
    #  Scheduler callbacks (called from background thread)                 #
    # ------------------------------------------------------------------ #

    def release_ended_meetings(self) -> int:
        today        = date.today().isoformat()
        current_time = datetime.now().strftime("%H:%M")
        return self._booking_repo.deactivate_ended_bookings(today, current_time)

    def daily_cleanup(self) -> int:
        return self._booking_repo.deactivate_past_bookings(date.today().isoformat())

    # ------------------------------------------------------------------ #
    #  Private helpers                                                     #
    # ------------------------------------------------------------------ #

    @staticmethod
    def _first_booking_detail(overlapping: list) -> Optional[dict]:
        if not overlapping:
            return None
        b = overlapping[0]
        return {
            "id":         b.id,
            "title":      b.title,
            "organizer":  b.organizer,
            "start_time": b.start_time,
            "end_time":   b.end_time,
        }

    @staticmethod
    def _to_response(booking: Booking) -> BookingResponseSchema:
        return BookingResponseSchema(
            id=booking.id,
            room_id=booking.room_id,
            room_name=booking.room.name if booking.room else f"Room {booking.room_id}",
            title=booking.title,
            organizer=booking.organizer,
            attendees_count=booking.attendees_count,
            booking_date=booking.booking_date,
            start_time=booking.start_time,
            end_time=booking.end_time,
            is_active=booking.is_active,
            created_at=booking.created_at,
        )

    # -- Validation -------------------------------------------------------

    @staticmethod
    def _validate_date(date_str: str) -> None:
        try:
            booking_date = parse_date(date_str)
        except ValueError as exc:
            raise BookingServiceError(str(exc)) from exc
        if booking_date < date.today():
            raise BookingServiceError(
                f"Cannot book a room for a past date ({date_str})."
            )

    @staticmethod
    def _validate_time_range(start_time: str, end_time: str) -> None:
        try:
            start = parse_time(start_time)
            end   = parse_time(end_time)
        except ValueError as exc:
            raise BookingServiceError(str(exc)) from exc
        if start >= end:
            raise BookingServiceError(
                "Start time must be earlier than end time."
            )

    @staticmethod
    def _validate_office_hours(start_time: str, end_time: str) -> None:
        start = parse_time(start_time)
        end   = parse_time(end_time)
        office_open  = parse_time(f"{settings.OFFICE_START_HOUR:02d}:00")
        office_close = parse_time(f"{settings.OFFICE_END_HOUR:02d}:00")

        if start < office_open:
            raise BookingServiceError(
                f"Bookings cannot start before {settings.OFFICE_START_HOUR}:00 AM."
            )
        if end > office_close:
            raise BookingServiceError(
                f"Bookings cannot end after {settings.OFFICE_END_HOUR}:00 "
                f"({settings.OFFICE_END_HOUR - 12}:00 PM)."
            )
