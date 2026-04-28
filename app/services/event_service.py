import asyncio
import logging
import random

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.dtos import EventCreateRequest
from app.infra.database import SessionLocal
from app.models import Event, EventStatus

logger = logging.getLogger(__name__)

MAX_RETRIES = 3
FAILURE_RATE = 0.3

def create_event(db: Session, payload: EventCreateRequest) -> tuple[Event, bool]:
    existing_event = get_event_by_event_id(db, payload.event_id)
    if existing_event:
        return existing_event, False

    new_event = Event(
        event_id=payload.event_id,
        payload=payload.payload,
        status=EventStatus.PENDING,
        retries=0,
    )
    db.add(new_event)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        concurrent_event = get_event_by_event_id(db, payload.event_id)
        if concurrent_event:
            return concurrent_event, False
        raise

    db.refresh(new_event)
    return new_event, True


def get_event_by_event_id(db: Session, event_id: str) -> Event | None:
    statement = select(Event).where(Event.event_id == event_id)
    return db.execute(statement).scalar_one_or_none()


def list_events(db: Session, limit: int, offset: int) -> tuple[int, list[Event]]:
    total_count_statement = select(func.count(Event.id))
    total_count = db.execute(total_count_statement).scalar_one()

    events_statement = (
        select(Event)
        .order_by(Event.created_at.desc(), Event.id.desc())
        .limit(limit)
        .offset(offset)
    )
    events = list(db.execute(events_statement).scalars().all())
    return total_count, events
    

async def proccess_event(event_id: str) -> None:
    db_session = SessionLocal()
    try:
        event = get_event_by_event_id(db_session, event_id)
        if not event:
            logger.warning("event_not_found", extra={"event_id": event_id})
            return

        if event.status in (EventStatus.PROCESSED, EventStatus.FAILED):
            logger.info(
                "event_already_finalized",
                extra={"event_id": event.event_id, "status": event.status.value},
            )
            return

        should_fail_event = random.random() < FAILURE_RATE

        for attempt in range(1, MAX_RETRIES + 1):
            try:
                event.retries = attempt
                db_session.commit()
                await asyncio.sleep(0.05)

                if should_fail_event:
                    raise RuntimeError("Simulated processing failure")

                event.status = EventStatus.PROCESSED
                db_session.commit()
                logger.info(
                    "event_processed",
                    extra={"event_id": event_id, "attempt": attempt},
                )
                return
            except Exception as exc:
                logger.warning(
                    "event_processing_retry",
                    extra={
                        "event_id": event_id,
                        "attempt": attempt,
                        "error": str(exc),
                    },
                )
                if attempt == MAX_RETRIES:
                    event.status = EventStatus.FAILED
                    db_session.commit()
                    logger.error(
                        "event_failed",
                        extra={"event_id": event_id, "retries": MAX_RETRIES},
                    )
                    return

                await asyncio.sleep(0.1 * attempt)
    finally:
        db_session.close()
