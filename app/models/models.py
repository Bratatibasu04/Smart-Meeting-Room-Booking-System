"""SQLAlchemy ORM models for the Meeting Room Booking System."""
from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from app.database.database import Base


class Room(Base):
    """A physical meeting room in the office."""

    __tablename__ = "rooms"

    id          = Column(Integer, primary_key=True, index=True)
    name        = Column(String(100), unique=True, nullable=False)
    capacity    = Column(Integer, nullable=False)
    description = Column(String(255), nullable=True)
    icon        = Column(String(60), default="bi-door-open", nullable=False)

    bookings = relationship(
        "Booking",
        back_populates="room",
        cascade="all, delete-orphan",
    )


class Booking(Base):
    """A single meeting room reservation."""

    __tablename__ = "bookings"

    id              = Column(Integer, primary_key=True, index=True)
    room_id         = Column(Integer, ForeignKey("rooms.id"), nullable=False)
    title           = Column(String(200), nullable=False)
    organizer       = Column(String(100), nullable=False)
    attendees_count = Column(Integer, nullable=False)

    # Date/time stored as plain strings for timezone-agnostic simplicity.
    # booking_date : ISO-8601 date   e.g. "2025-07-21"
    # start_time   : HH:MM (24h)     e.g. "09:30"
    # end_time     : HH:MM (24h)     e.g. "11:00"
    booking_date = Column(String(10), nullable=False, index=True)
    start_time   = Column(String(5),  nullable=False)
    end_time     = Column(String(5),  nullable=False)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    is_active  = Column(Boolean, default=True, nullable=False, index=True)

    room = relationship("Room", back_populates="bookings")
