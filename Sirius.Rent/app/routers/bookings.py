from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.auth import get_current_user_optional
from app.database import get_db
from app.models import Booking, BookingStatus, Room, User, UserRole
from app.schemas import BookingCreate, BookingOut

router = APIRouter(prefix="/bookings", tags=["bookings"])


def has_conflict(db: Session, room_id: int, start_time, end_time, exclude_booking_id: Optional[int] = None) -> bool:
    query = db.query(Booking).filter(
        Booking.room_id == room_id,
        Booking.status == BookingStatus.active,
        Booking.start_time < end_time,
        Booking.end_time > start_time,
    )
    if exclude_booking_id is not None:
        query = query.filter(Booking.id != exclude_booking_id)
    return db.query(query.exists()).scalar()


@router.post("", response_model=BookingOut, status_code=status.HTTP_201_CREATED)
def create_booking(
    payload: BookingCreate,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    room = db.query(Room).filter(Room.id == payload.room_id).first()
    if not room:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Пространство не найдено")

    if has_conflict(db, payload.room_id, payload.start_time, payload.end_time):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Пространство уже занято на выбранное время",
        )

    username = current_user.username if current_user else payload.username
    if not username:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Не указано имя пользователя")

    booking = Booking(
        room_id=payload.room_id,
        user_id=current_user.id if current_user else None,
        username=username,
        start_time=payload.start_time,
        end_time=payload.end_time,
        status=BookingStatus.active,
    )
    db.add(booking)
    db.commit()
    db.refresh(booking)
    return booking


@router.delete("/{booking_id}", status_code=status.HTTP_200_OK)
def cancel_booking(
    booking_id: int,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    booking = db.query(Booking).filter(Booking.id == booking_id).first()
    if not booking:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Бронирование не найдено")

    if current_user is not None and current_user.role != UserRole.admin:
        if booking.user_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Вы можете отменять только свои бронирования",
            )

    booking.status = BookingStatus.cancelled
    db.commit()
    return {"detail": "Бронирование отменено"}
