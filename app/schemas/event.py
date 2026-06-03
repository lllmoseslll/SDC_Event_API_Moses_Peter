from pydantic import BaseModel, field_validator
from datetime import datetime
from app.models.event import SportEnum, StatusEnum

class EventCreate(BaseModel):
    name: str
    sport: SportEnum
    start_time: datetime
    venue: str

    @field_validator("start_time")
    @classmethod
    def must_have_timezone(cls, v):
        if v.tzinfo is None:
            raise ValueError("start_time must include timezone e.g. 2025-08-10T15:00:00Z")
        return v


class EventResponse(BaseModel):
    id: str
    name: str
    sport: SportEnum
    start_time: datetime
    status: StatusEnum
    venue: str

    class Config:
        from_attributes = True


class StatusUpdate(BaseModel):
    status: StatusEnum
