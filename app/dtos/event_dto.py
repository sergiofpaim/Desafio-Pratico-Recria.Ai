from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.models import EventStatus


class EventCreateRequest(BaseModel):
    event_id: str = Field(min_length=1, max_length=255)
    payload: dict[str, Any]


class EventCreateResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    event_id: str
    payload: dict[str, Any]
    status: EventStatus
    retries: int
    created_at: datetime
    created: bool


class EventStatusItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    event_id: str
    status: EventStatus
    retries: int
    created_at: datetime


class EventStatusListResponse(BaseModel):
    total: int
    limit: int
    offset: int
    items: list[EventStatusItem]
