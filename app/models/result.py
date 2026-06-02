from sqlalchemy import Column, String, Integer, ForeignKey, Enum as SAEnum
from sqlalchemy.orm import relationship
from app.database import Base
import enum

class WinnerEnum(str, enum.Enum):
    home = "home"
    away = "away"
    draw = "draw"

class Result(Base):
    __tablename__ = "results"
    event_id   = Column(String, ForeignKey("events.id"), primary_key=True)
    home_score = Column(Integer, nullable=False)
    away_score = Column(Integer, nullable=False)
    winner     = Column(SAEnum(WinnerEnum), nullable=False)
    event      = relationship("Event", back_populates="result")
