"""Repository for Room data access — no business logic lives here."""
from typing import List, Optional

from sqlalchemy.orm import Session

from app.models.models import Room


class RoomRepository:
    """Data-access layer for Room entities."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def get_all(self) -> List[Room]:
        return self._db.query(Room).order_by(Room.id).all()

    def get_by_id(self, room_id: int) -> Optional[Room]:
        return self._db.query(Room).filter(Room.id == room_id).first()
