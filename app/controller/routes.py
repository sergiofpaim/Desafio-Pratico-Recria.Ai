from fastapi import APIRouter, BackgroundTasks, Depends, Query, status
from sqlalchemy.orm import Session

from app.dtos import (
    EventCreateRequest,
    EventCreateResponse,
    EventStatusItem,
    EventStatusListResponse,
)
from app.infra.database import get_db
from app.services import create_event, list_events, proccess_event

router = APIRouter(prefix="/events", tags=["events"])


@router.post("", response_model=EventCreateResponse, status_code=status.HTTP_202_ACCEPTED)
def create_event_endpoint(
    payload: EventCreateRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
) -> EventCreateResponse:
    event, was_created = create_event(db, payload)

    if was_created:
        background_tasks.add_task(proccess_event, event.event_id)

    return EventCreateResponse(
        id=event.id,
        event_id=event.event_id,
        payload=event.payload,
        status=event.status,
        retries=event.retries,
        created_at=event.created_at,
        created=was_created,
    )


@router.get("/status", response_model=EventStatusListResponse)
def list_events_status(
    limit: int = Query(default=10, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> EventStatusListResponse:
    total_count, event_rows = list_events(db, limit=limit, offset=offset)
    items = [EventStatusItem.model_validate(item) for item in event_rows]
    return EventStatusListResponse(total=total_count, limit=limit, offset=offset, items=items)
