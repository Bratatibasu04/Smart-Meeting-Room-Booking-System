"""
REST API route definitions.

All routes are mounted under the /api prefix (set in main.py).

  GET    /rooms                — list all rooms
  GET    /rooms/status         — rooms with current availability
  GET    /available            — available rooms for a time window
  GET    /bookings             — list bookings (filterable)
  POST   /book                 — create a booking
  DELETE /bookings/{id}        — cancel a booking
"""
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.schemas.schemas import (
    BookingCreateSchema,
    BookingResponseSchema,
    RoomSchema,
    RoomStatusSchema,
)
from app.services.booking_service import BookingService, BookingServiceError

router = APIRouter()


# ---------------------------------------------------------------------------
# Dependency
# ---------------------------------------------------------------------------

def _get_service(db: Session = Depends(get_db)) -> BookingService:
    return BookingService(db)


# ---------------------------------------------------------------------------
# Room endpoints
# ---------------------------------------------------------------------------

@router.get("/rooms", response_model=List[RoomSchema], tags=["Rooms"])
def get_all_rooms(service: BookingService = Depends(_get_service)):
    """Return the static list of all meeting rooms."""
    return service.get_all_rooms()


@router.get("/rooms/status", response_model=List[RoomStatusSchema], tags=["Rooms"])
def get_rooms_status(
    booking_date: Optional[str] = Query(None, description="YYYY-MM-DD"),
    start_time:   Optional[str] = Query(None, description="HH:MM"),
    end_time:     Optional[str] = Query(None, description="HH:MM"),
    service: BookingService = Depends(_get_service),
):
    """
    Return all rooms with their availability status.
    If no query parameters are supplied, the current moment is used.
    """
    try:
        return service.get_rooms_with_status(booking_date, start_time, end_time)
    except BookingServiceError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


# ---------------------------------------------------------------------------
# Availability endpoint
# ---------------------------------------------------------------------------

@router.get("/available", response_model=List[RoomStatusSchema], tags=["Availability"])
def get_available_rooms(
    booking_date:    str = Query(..., description="YYYY-MM-DD"),
    start_time:      str = Query(..., description="HH:MM"),
    end_time:        str = Query(..., description="HH:MM"),
    attendees_count: int = Query(1, ge=1, description="Number of attendees"),
    service: BookingService = Depends(_get_service),
):
    """Return rooms available for the specified date, time window, and headcount."""
    try:
        return service.get_available_rooms(
            booking_date, start_time, end_time, attendees_count
        )
    except BookingServiceError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


# ---------------------------------------------------------------------------
# Booking CRUD endpoints
# ---------------------------------------------------------------------------

@router.get("/bookings", response_model=List[BookingResponseSchema], tags=["Bookings"])
def get_bookings(
    booking_date:     Optional[str] = Query(None, description="Filter by date YYYY-MM-DD"),
    room_id:          Optional[int] = Query(None, description="Filter by room ID"),
    include_inactive: bool          = Query(False, description="Include past / cancelled bookings"),
    service: BookingService = Depends(_get_service),
):
    """Retrieve bookings with optional filters."""
    return service.get_bookings(booking_date, room_id, include_inactive)


@router.post(
    "/book",
    response_model=BookingResponseSchema,
    status_code=201,
    tags=["Bookings"],
)
def create_booking(
    payload: BookingCreateSchema,
    service: BookingService = Depends(_get_service),
):
    """Create a new meeting room booking."""
    try:
        return service.create_booking(payload)
    except BookingServiceError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.delete("/bookings/{booking_id}", tags=["Bookings"])
def delete_booking(
    booking_id: int,
    service: BookingService = Depends(_get_service),
):
    """Cancel (delete) a booking by its ID."""
    try:
        return service.delete_booking(booking_id)
    except BookingServiceError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
