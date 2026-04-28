from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from app.infra.database import Base, get_db
from app.main import app
from app.models import Event, EventStatus
from app.services import event_service

EVENT_CREATE_ID = "evt-create-1"
EVENT_DUPLICATE_ID = "evt-dup-1"
EVENT_FAIL_ID = "evt-fail-1"


def _post_event(client: TestClient, event_id: str, payload: dict) -> dict:
    response = client.post(
        "/events",
        json={"event_id": event_id, "payload": payload},
    )
    assert response.status_code == 202
    return response.json()


def _get_event(db_session_factory: sessionmaker, event_id: str) -> Event:
    with db_session_factory() as db:
        return db.execute(select(Event).where(Event.event_id == event_id)).scalar_one()


def _count_events(db_session_factory: sessionmaker, event_id: str) -> int:
    with db_session_factory() as db:
        events = list(db.execute(select(Event).where(Event.event_id == event_id)).scalars().all())
    return len(events)


@pytest.fixture()
def test_client(tmp_path, monkeypatch) -> Generator[tuple[TestClient, sessionmaker], None, None]:
    db_path = Path(tmp_path) / "test.db"
    engine = create_engine(
        f"sqlite:///{db_path}",
        connect_args={"check_same_thread": False},
    )
    testing_session_factory = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    def override_get_db() -> Generator[Session, None, None]:
        db = testing_session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    monkeypatch.setattr(event_service, "SessionLocal", testing_session_factory)

    async def no_sleep(_: float) -> None:
        return None

    monkeypatch.setattr(event_service.asyncio, "sleep", no_sleep)

    with TestClient(app) as client:
        yield client, testing_session_factory

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def test_create_event(test_client, monkeypatch) -> None:
    client, db_session_factory = test_client
    monkeypatch.setattr(event_service.random, "random", lambda: 0.9)

    response_body = _post_event(client, EVENT_CREATE_ID, {"source": "unit-test"})
    assert response_body["event_id"] == EVENT_CREATE_ID
    assert response_body["created"] is True

    created_event = _get_event(db_session_factory, EVENT_CREATE_ID)
    assert created_event.status == EventStatus.PROCESSED
    assert created_event.retries == 1


def test_idempotency_with_same_event_id(test_client, monkeypatch) -> None:
    client, db_session_factory = test_client
    monkeypatch.setattr(event_service.random, "random", lambda: 0.9)

    first_response = _post_event(client, EVENT_DUPLICATE_ID, {"v": 1})
    second_response = _post_event(client, EVENT_DUPLICATE_ID, {"v": 999})

    assert first_response["created"] is True
    assert second_response["created"] is False
    assert _count_events(db_session_factory, EVENT_DUPLICATE_ID) == 1

    persisted_event = _get_event(db_session_factory, EVENT_DUPLICATE_ID)
    assert persisted_event.payload == {"v": 1}


def test_failure_flow_with_retry_limit(test_client, monkeypatch) -> None:
    client, db_session_factory = test_client
    monkeypatch.setattr(event_service.random, "random", lambda: 0.0)

    _post_event(client, EVENT_FAIL_ID, {"case": "always-fail"})

    failed_event = _get_event(db_session_factory, EVENT_FAIL_ID)
    assert failed_event.status == EventStatus.FAILED
    assert failed_event.retries == event_service.MAX_RETRIES
