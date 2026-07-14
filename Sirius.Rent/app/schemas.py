from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models import UserRole, BookingStatus


# ---------- Auth / User ----------

class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=64)
    password: str = Field(min_length=6, max_length=128)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    role: UserRole
    created_at: datetime


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ---------- Room ----------

class RoomBase(BaseModel):
    name: str = Field(min_length=1, max_length=128)
    capacity: int = Field(gt=0)
    equipment: List[str] = Field(default_factory=list)


class RoomCreate(RoomBase):
    pass


class RoomUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=128)
    capacity: Optional[int] = Field(default=None, gt=0)
    equipment: Optional[List[str]] = None


class RoomOut(RoomBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime


# ---------- Booking ----------

class BookingCreate(BaseModel):
    room_id: int
    start_time: datetime
    end_time: datetime
    username: Optional[str] = Field(default=None, max_length=64)

    @field_validator("end_time")
    @classmethod
    def end_after_start(cls, v, info):
        start = info.data.get("start_time")
        if start is not None and v <= start:
            raise ValueError("end_time должно быть позже start_time")
        return v


class BookingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    room_id: int
    username: str
    start_time: datetime
    end_time: datetime
    status: BookingStatus
    created_at: datetime
