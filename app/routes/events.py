from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.errors import bad_request, not_found
from app.schemas.event import EventCreate, EventRead, EventUpdate
from app.services import events as event_service
from app.services.exceptions import (
    ApplicationNotFoundError,
    EventNotFoundError,
    InvalidEventCompletionError,
)


application_events_router = APIRouter(
    prefix="/v1/applications", tags=["events"]
)
events_router = APIRouter(prefix="/v1/events", tags=["events"])


@application_events_router.post(
    "/{application_id}/events",
    response_model=EventRead,
    status_code=status.HTTP_201_CREATED,
)
def create_event(
    application_id: int,
    payload: EventCreate,
    response: Response,
    db: Session = Depends(get_db),
) -> EventRead:
    try:
        event = event_service.create_event(
            db,
            application_id=application_id,
            **payload.model_dump(),
        )
    except ApplicationNotFoundError:
        raise not_found(
            "application_not_found",
            "No application exists with the given id.",
        )
    except InvalidEventCompletionError as exc:
        raise bad_request("invalid_event_completion", exc.message)
    response.headers["Location"] = f"/v1/events/{event.id}"
    return EventRead.model_validate(event)


@application_events_router.get(
    "/{application_id}/events",
    response_model=list[EventRead],
)
def list_events_for_application(
    application_id: int,
    db: Session = Depends(get_db),
) -> list[EventRead]:
    try:
        events = event_service.list_events_for_application(
            db, application_id
        )
    except ApplicationNotFoundError:
        raise not_found(
            "application_not_found",
            "No application exists with the given id.",
        )
    return [EventRead.model_validate(e) for e in events]


@events_router.get("/{event_id}", response_model=EventRead)
def get_event(
    event_id: int, db: Session = Depends(get_db)
) -> EventRead:
    try:
        event = event_service.get_event(db, event_id)
    except EventNotFoundError:
        raise not_found(
            "event_not_found",
            "No event exists with the given id.",
        )
    return EventRead.model_validate(event)


@events_router.patch("/{event_id}", response_model=EventRead)
def update_event(
    event_id: int,
    payload: EventUpdate,
    db: Session = Depends(get_db),
) -> EventRead:
    try:
        event = event_service.update_event(
            db, event_id, payload.model_dump(exclude_unset=True)
        )
    except EventNotFoundError:
        raise not_found(
            "event_not_found",
            "No event exists with the given id.",
        )
    except InvalidEventCompletionError as exc:
        raise bad_request("invalid_event_completion", exc.message)
    return EventRead.model_validate(event)


@events_router.delete(
    "/{event_id}", status_code=status.HTTP_204_NO_CONTENT
)
def delete_event(
    event_id: int, db: Session = Depends(get_db)
) -> Response:
    try:
        event_service.delete_event(db, event_id)
    except EventNotFoundError:
        raise not_found(
            "event_not_found",
            "No event exists with the given id.",
        )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
