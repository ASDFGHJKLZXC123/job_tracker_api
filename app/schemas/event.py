from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.enums import EventKind


class EventCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: EventKind
    scheduled_at: datetime
    completed_at: datetime | None = None
    notes: str | None = None


class EventUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: EventKind | None = None
    scheduled_at: datetime | None = None
    completed_at: datetime | None = None
    notes: str | None = None


class EventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    application_id: int
    kind: EventKind
    scheduled_at: datetime
    completed_at: datetime | None = None
    notes: str | None = None
    created_at: datetime
    updated_at: datetime
