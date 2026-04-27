from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.event import Event


def get(db: Session, event_id: int) -> Event | None:
    return db.get(Event, event_id)


def list_for_application(db: Session, application_id: int) -> list[Event]:
    stmt = (
        select(Event)
        .where(Event.application_id == application_id)
        .order_by(Event.scheduled_at.asc(), Event.id.asc())
    )
    return list(db.scalars(stmt))


def create(
    db: Session,
    *,
    application_id: int,
    kind: str,
    scheduled_at: datetime,
    completed_at: datetime | None,
    notes: str | None,
) -> Event:
    event = Event(
        application_id=application_id,
        kind=kind,
        scheduled_at=scheduled_at,
        completed_at=completed_at,
        notes=notes,
    )
    db.add(event)
    db.flush()
    db.refresh(event)
    return event


def update(db: Session, event: Event, fields: dict) -> Event:
    for key, value in fields.items():
        setattr(event, key, value)
    db.flush()
    db.refresh(event)
    return event


def delete(db: Session, event: Event) -> None:
    db.delete(event)
    db.flush()
