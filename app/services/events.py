from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.enums import EventKind
from app.models.event import Event
from app.repositories import event as event_repo
from app.services import applications as application_service
from app.services.exceptions import (
    EventNotFoundError,
    InvalidEventCompletionError,
)


def _coerce_kind(value: Any) -> str:
    if isinstance(value, EventKind):
        return value.value
    return EventKind(value).value


def _validate_completion(
    *, scheduled_at: datetime, completed_at: datetime | None
) -> None:
    if completed_at is None:
        return
    if completed_at < scheduled_at:
        raise InvalidEventCompletionError(
            message="completed_at must not be earlier than scheduled_at."
        )
    if completed_at > datetime.now(timezone.utc):
        raise InvalidEventCompletionError(
            message="completed_at must not be in the future."
        )


def get_event(db: Session, event_id: int) -> Event:
    event = event_repo.get(db, event_id)
    if event is None:
        raise EventNotFoundError(f"event {event_id} not found")
    return event


def list_events_for_application(
    db: Session, application_id: int
) -> list[Event]:
    # Ensure parent exists; raises ApplicationNotFoundError otherwise.
    application_service.get_application(db, application_id)
    return event_repo.list_for_application(db, application_id)


def create_event(
    db: Session,
    *,
    application_id: int,
    kind: EventKind | str,
    scheduled_at: datetime,
    completed_at: datetime | None,
    notes: str | None,
) -> Event:
    # Confirm the parent application exists; raises ApplicationNotFoundError.
    application_service.get_application(db, application_id)

    _validate_completion(
        scheduled_at=scheduled_at, completed_at=completed_at
    )

    event = event_repo.create(
        db,
        application_id=application_id,
        kind=_coerce_kind(kind),
        scheduled_at=scheduled_at,
        completed_at=completed_at,
        notes=notes,
    )
    db.commit()
    db.refresh(event)
    return event


def update_event(
    db: Session, event_id: int, fields: dict
) -> Event:
    event = get_event(db, event_id)

    # Determine post-patch values for completion validation.
    post_scheduled_at: datetime = (
        fields["scheduled_at"]
        if "scheduled_at" in fields
        else event.scheduled_at
    )
    post_completed_at: datetime | None = (
        fields["completed_at"]
        if "completed_at" in fields
        else event.completed_at
    )

    _validate_completion(
        scheduled_at=post_scheduled_at,
        completed_at=post_completed_at,
    )

    coerced: dict = {}
    for key, value in fields.items():
        if key == "kind" and value is not None:
            coerced[key] = _coerce_kind(value)
        else:
            coerced[key] = value

    if not coerced:
        return event

    event_repo.update(db, event, coerced)
    db.commit()
    db.refresh(event)
    return event


def delete_event(db: Session, event_id: int) -> None:
    event = get_event(db, event_id)
    event_repo.delete(db, event)
    db.commit()
