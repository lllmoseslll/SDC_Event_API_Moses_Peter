from pydantic import BaseModel
from app.models.result import WinnerEnum

class ResultCreate(BaseModel):
    home_score: int
    away_score: int
    winner: WinnerEnum


class ResultResponse(BaseModel):
    event_id: str
    home_score: int
    away_score: int
    winner: WinnerEnum

    class Config:
        from_attributes = True
