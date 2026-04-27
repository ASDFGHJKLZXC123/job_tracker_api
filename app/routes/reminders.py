from typing import Literal

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.errors import not_found
from app.schemas.reminder import (
    ReminderCreate,
    ReminderRead,
    ReminderUpdate,
)
from app.services import reminders as reminder_service
from app.services.exceptions import (
    ApplicationNotFoundError,
    ReminderNotFoundError,
)


application_reminders_router = APIRouter(
    prefix="/v1/applications", tags=["reminders"]
)
reminders_router = APIRouter(prefix="/v1/reminders", tags=["reminders"])


@application_reminders_router.post(
    "/{application_id}/reminders",
    response_model=ReminderRead,
    status_code=status.HTTP_201_CREATED,
)
def create_reminder(
    application_id: int,
    payload: ReminderCreate,
    response: Response,
    db: Session = Depends(get_db),
) -> ReminderRead:
    try:
        reminder = reminder_service.create_reminder(
            db,
            application_id=application_id,
            **payload.model_dump(),
        )
    except ApplicationNotFoundError:
        raise not_found(
            "application_not_found",
            "No application exists with the given id.",
        )
    response.headers["Location"] = f"/v1/reminders/{reminder.id}"
    return ReminderRead.model_validate(reminder)


@application_reminders_router.get(
    "/{application_id}/reminders",
    response_model=list[ReminderRead],
)
def list_reminders_for_application(
    application_id: int,
    db: Session = Depends(get_db),
) -> list[ReminderRead]:
    try:
        reminders = reminder_service.list_reminders_for_application(
            db, application_id
        )
    except ApplicationNotFoundError:
        raise not_found(
            "application_not_found",
            "No application exists with the given id.",
        )
    return [ReminderRead.model_validate(r) for r in reminders]


@reminders_router.get("", response_model=list[ReminderRead])
def list_reminders(
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    due: Literal["actionable"] | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[ReminderRead]:
    if due == "actionable":
        # Pagination is intentionally ignored for the actionable feed.
        reminders = reminder_service.list_actionable_reminders(db)
    else:
        reminders = reminder_service.list_reminders(
            db, limit=limit, offset=offset
        )
    return [ReminderRead.model_validate(r) for r in reminders]


@reminders_router.patch("/{reminder_id}", response_model=ReminderRead)
def update_reminder(
    reminder_id: int,
    payload: ReminderUpdate,
    db: Session = Depends(get_db),
) -> ReminderRead:
    try:
        reminder = reminder_service.update_reminder(
            db, reminder_id, payload.model_dump(exclude_unset=True)
        )
    except ReminderNotFoundError:
        raise not_found(
            "reminder_not_found",
            "No reminder exists with the given id.",
        )
    return ReminderRead.model_validate(reminder)


@reminders_router.delete(
    "/{reminder_id}", status_code=status.HTTP_204_NO_CONTENT
)
def delete_reminder(
    reminder_id: int, db: Session = Depends(get_db)
) -> Response:
    try:
        reminder_service.delete_reminder(db, reminder_id)
    except ReminderNotFoundError:
        raise not_found(
            "reminder_not_found",
            "No reminder exists with the given id.",
        )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
