from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime, timezone
from typing import Optional
from app.database import get_db
from app.models.event import Event, SportEnum, StatusEnum
from app.models.result import Result
from app.schemas.event import EventCreate, EventResponse, StatusUpdate
from app.schemas.result import ResultCreate, ResultResponse

router = APIRouter(prefix="/api/v1/events", tags=["events"])



@router.post("/", response_model=EventResponse, status_code=201)
def create_event(payload: EventCreate, db: Session = Depends(get_db)):
    event = Event(
        name=payload.name,
        sport=payload.sport,
        start_time=payload.start_time.astimezone(timezone.utc),
        venue=payload.venue,
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


@router.get("/", response_model=list[EventResponse])
def list_events(
    sport:     Optional[SportEnum]  = None,
    status:    Optional[StatusEnum] = None,
    date_from: Optional[datetime]   = None,
    date_to:   Optional[datetime]   = None,
    db: Session = Depends(get_db),
):
    query = db.query(Event)
    if sport:      query = query.filter(Event.sport == sport)
    if status:     query = query.filter(Event.status == status)
    if date_from:  query = query.filter(Event.start_time >= date_from)
    if date_to:    query = query.filter(Event.start_time <= date_to)
    return query.order_by(Event.start_time.desc()).all()


@router.get("/{event_id}", response_model=EventResponse)
def get_event(event_id: str, db: Session = Depends(get_db)):
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(404, "Event not found")
    return event


@router.patch("/{event_id}/status", response_model=EventResponse)
def update_status(event_id: str, payload: StatusUpdate, db: Session = Depends(get_db)):
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(404, "Event not found")
    current, new = event.status, payload.status
    if current == StatusEnum.completed or current == StatusEnum.cancelled:
        raise HTTPException(400, f"'{current}' is a terminal state, no further transitions allowed")
    if current == StatusEnum.scheduled and new not in (StatusEnum.live, StatusEnum.cancelled):
        raise HTTPException(400, f"Scheduled events can only move to 'live' or 'cancelled'")
    if current == StatusEnum.live and new not in (StatusEnum.completed, StatusEnum.cancelled):
        raise HTTPException(400, f"Live events can only move to 'completed' or 'cancelled'")
    event.status = payload.status
    db.commit()
    db.refresh(event)
    return event


@router.post("/{event_id}/result", response_model=ResultResponse, status_code=201)
def record_result(event_id: str, payload: ResultCreate, db: Session = Depends(get_db)):
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(404, "Event not found")
    if event.status != StatusEnum.completed:
        raise HTTPException(400, f"Event must be 'completed' to record a result, currently '{event.status}'")
    if event.result:
        raise HTTPException(409, "A result already exists for this event")
    result = Result(
        event_id=event_id,
        home_score=payload.home_score,
        away_score=payload.away_score,
        winner=payload.winner,
    )
    db.add(result)
    db.commit()
    db.refresh(result)
    return result
