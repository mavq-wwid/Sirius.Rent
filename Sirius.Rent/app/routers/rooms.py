from datetime import date, datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.auth import require_admin
from app.database import get_db
from app.models import Booking, BookingStatus, Room
from app.schemas import BookingOut, RoomCreate, RoomOut, RoomUpdate

router = APIRouter(prefix="/rooms", tags=["rooms"])


@router.post("", response_model=RoomOut, status_code=status.HTTP_201_CREATED)
def create_room(payload: RoomCreate, db: Session = Depends(get_db), _admin=Depends(require_admin)):
    room = Room(name=payload.name, capacity=payload.capacity, equipment=payload.equipment)
    db.add(room)
    db.commit()
    db.refresh(room)
    return room


@router.get("", response_model=List[RoomOut])
def list_rooms(
    min_capacity: Optional[int] = Query(default=None, ge=1),
    equipment: Optional[str] = Query(default=None, description="Название требуемого оборудования"),
    db: Session = Depends(get_db),
):
    query = db.query(Room)
    if min_capacity is not None:
        query = query.filter(Room.capacity >= min_capacity)
    rooms = query.all()
    if equipment:
        rooms = [r for r in rooms if equipment in (r.equipment or [])]
    return rooms


@router.get("/available", response_model=List[RoomOut])
def available_rooms(
    start: datetime = Query(...),
    end: datetime = Query(...),
    capacity: Optional[int] = Query(default=None, ge=1),
    db: Session = Depends(get_db),
):
    if end <= start:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="end должно быть позже start")

    query = db.query(Room)
    if capacity is not None:
        query = query.filter(Room.capacity >= capacity)
    rooms = query.all()

    busy_room_ids = {
        b.room_id
        for b in db.query(Booking).filter(
            Booking.status == BookingStatus.active,
            Booking.start_time < end,
            Booking.end_time > start,
        )
    }
    return [r for r in rooms if r.id not in busy_room_ids]


@router.get("/{room_id}", response_model=RoomOut)
def get_room(room_id: int, db: Session = Depends(get_db)):
    room = db.query(Room).filter(Room.id == room_id).first()
    if not room:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Пространство не найдено")
    return room


@router.put("/{room_id}", response_model=RoomOut)
def update_room(room_id: int, payload: RoomUpdate, db: Session = Depends(get_db), _admin=Depends(require_admin)):
    room = db.query(Room).filter(Room.id == room_id).first()
    if not room:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Пространство не найдено")

    data = payload.model_dump(exclude_unset=True)
    for field, value in data.items():
        setattr(room, field, value)

    db.commit()
    db.refresh(room)
    return room


@router.delete("/{room_id}", status_code=status.HTTP_200_OK)
def delete_room(room_id: int, db: Session = Depends(get_db), _admin=Depends(require_admin)):
    room = db.query(Room).filter(Room.id == room_id).first()
    if not room:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Пространство не найдено")
    db.delete(room)
    db.commit()
    return {"detail": "Пространство удалено"}


@router.get("/{room_id}/bookings", response_model=List[BookingOut])
def room_bookings(room_id: int, booking_date: date = Query(..., alias="date"), db: Session = Depends(get_db)):
    room = db.query(Room).filter(Room.id == room_id).first()
    if not room:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Пространство не найдено")

    day_start = datetime.combine(booking_date, datetime.min.time())
    day_end = datetime.combine(booking_date, datetime.max.time())

    bookings = (
        db.query(Booking)
        .filter(
            Booking.room_id == room_id,
            Booking.start_time <= day_end,
            Booking.end_time >= day_start,
        )
        .all()
    )
    return bookings
