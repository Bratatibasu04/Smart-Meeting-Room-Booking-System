"""
SQLAlchemy database setup.

Uses SQLite so the application runs without any external database server.
The database file (meeting_rooms.db) is created automatically on first run.
"""
import logging

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.core.config import settings

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Engine & session factory
# ---------------------------------------------------------------------------

engine = create_engine(
    settings.DATABASE_URL,
    connect_args={"check_same_thread": False},  # required for SQLite + threads
    echo=False,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    """Shared declarative base for all ORM models."""
    pass


# ---------------------------------------------------------------------------
# FastAPI dependency
# ---------------------------------------------------------------------------

def get_db():
    """Yield a database session, then close it after the request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Initialisation helpers
# ---------------------------------------------------------------------------

def init_db() -> None:
    """Create all tables and seed initial room data."""
    # Import models so SQLAlchemy can discover them before create_all
    from app.models.models import Room, Booking  # noqa: F401

    Base.metadata.create_all(bind=engine)
    _seed_rooms()
    logger.info("Database initialised successfully")


def _seed_rooms() -> None:
    """Insert the 5 default meeting rooms if they do not already exist."""
    from app.models.models import Room

    db = SessionLocal()
    try:
        if db.query(Room).count() == 0:
            rooms = [
                Room(id=1, name="Room 1 – The Focus Pod",        capacity=4,
                     description="Ideal for small team huddles",       icon="bi-people"),
                Room(id=2, name="Room 2 – The Collaboration Hub", capacity=6,
                     description="Perfect for team syncs & standups",  icon="bi-people-fill"),
                Room(id=3, name="Room 3 – The Strategy Room",     capacity=8,
                     description="Great for cross-team workshops",     icon="bi-diagram-3"),
                Room(id=4, name="Room 4 – The Board Room",        capacity=10,
                     description="Executive and leadership meetings",  icon="bi-briefcase"),
                Room(id=5, name="Room 5 – The Auditorium",        capacity=15,
                     description="All-hands and company presentations", icon="bi-camera-video"),
            ]
            db.add_all(rooms)
            db.commit()
            logger.info("Seeded 5 meeting rooms")
    except Exception as exc:
        logger.error("Error seeding rooms: %s", exc)
        db.rollback()
    finally:
        db.close()
