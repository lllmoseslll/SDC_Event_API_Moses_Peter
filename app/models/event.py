from sqlalchemy import Column, String, DateTime, Enum as SAEnum
from sqlalchemy.orm import relationship
from app.database import Base
import enum, uuid

class SportEnum(str, enum.Enum):
    football   = "football"
    basketball = "basketball"
    tennis     = "tennis"
    other      = "other"

class StatusEnum(str, enum.Enum):
    scheduled = "scheduled"
    live      = "live"
    completed = "completed"
    cancelled = "cancelled"

class Event(Base):
    __tablename__ = "events"
    id         = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    name       = Column(String, nullable=False)
    sport      = Column(SAEnum(SportEnum), nullable=False)
    start_time = Column(DateTime(timezone=True), nullable=False)
    status     = Column(SAEnum(StatusEnum), default=StatusEnum.scheduled, nullable=False)
    venue      = Column(String, nullable=False)
    result     = relationship("Result", back_populates="event", uselist=False)
