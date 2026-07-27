"""
Pydantic v2 schemas for request validation and response serialisation.
"""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, field_validator


# ---------------------------------------------------------------------------
# Room schemas
# ---------------------------------------------------------------------------

class RoomSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id:          int
    name:        str
    capacity:    int
    description: Optional[str] = None
    icon:        Optional[str] = "bi-door-open"


class RoomStatusSchema(RoomSchema):
    """Room enriched with real-time or time-range availability."""

    is_available:    bool              = True
    current_booking: Optional[dict]   = None  # first overlapping booking details


# ---------------------------------------------------------------------------
# Booking schemas
# ---------------------------------------------------------------------------

class BookingCreateSchema(BaseModel):
    """Payload for POST /book."""

    room_id:         int
    title:           str
    organizer:       str
    attendees_count: int
    booking_date:    str   # YYYY-MM-DD
    start_time:      str   # HH:MM  (24-hour)
    end_time:        str   # HH:MM  (24-hour)

    @field_validator("title")
    @classmethod
    def title_not_empty(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Meeting title cannot be empty")
        return v

    @field_validator("organizer")
    @classmethod
    def organizer_not_empty(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Organizer name cannot be empty")
        return v

    @field_validator("attendees_count")
    @classmethod
    def attendees_positive(cls, v: int) -> int:
        if v < 1:
            raise ValueError("Attendees count must be at least 1")
        return v


class BookingResponseSchema(BaseModel):
    """Response payload returned for a booking record."""
    model_config = ConfigDict(from_attributes=True)

    id:              int
    room_id:         int
    room_name:       str
    title:           str
    organizer:       str
    attendees_count: int
    booking_date:    str
    start_time:      str
    end_time:        str
    is_active:       bool
    created_at:      datetime
