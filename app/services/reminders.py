from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.reminder import Reminder
from app.repositories import reminder as reminder_repo
from app.services import applications as application_service
from app.services.exceptions import ReminderNotFoundError


def get_reminder(db: Session, reminder_id: int) -> Reminder:
    reminder = reminder_repo.get(db, reminder_id)
    if reminder is None:
        raise ReminderNotFoundError(f"reminder {reminder_id} not found")
    return reminder


def list_reminders_for_application(
    db: Session, application_id: int
) -> list[Reminder]:
    # Ensure parent exists; raises ApplicationNotFoundError otherwise.
    application_service.get_application(db, application_id)
    return reminder_repo.list_for_application(db, application_id)


def list_reminders(
    db: Session, *, limit: int, offset: int
) -> list[Reminder]:
    return reminder_repo.list_all(db, limit=limit, offset=offset)


def list_actionable_reminders(db: Session) -> list[Reminder]:
    return reminder_repo.list_actionable(db)


def create_reminder(
    db: Session,
    *,
    application_id: int,
    due_at: datetime,
    message: str,
) -> Reminder:
    # Confirm parent application exists; raises ApplicationNotFoundError.
    application_service.get_application(db, application_id)

    reminder = reminder_repo.create(
        db,
        application_id=application_id,
        due_at=due_at,
        message=message,
    )
    db.commit()
    db.refresh(reminder)
    return reminder


def update_reminder(
    db: Session,
    reminder_id: int,
    fields: dict,
) -> Reminder:
    """Apply a patch to a reminder.

    Mirrors :func:`app.services.applications.update_application`: detects
    real changes before issuing an UPDATE so that ``updated_at`` is preserved
    on no-op patches. Handles three concerns at once:

    1. Field updates (``message``, ``due_at``).
    2. Completion: ``completed=True`` server-stamps ``completed_at`` if the
       reminder is currently incomplete; otherwise no-op (idempotent).
    3. Un-completion: ``completed=False`` clears ``completed_at`` if the
       reminder is currently complete; otherwise no-op (idempotent).

    If nothing actually changes, the resource is returned unchanged with no
    UPDATE issued.
    """
    reminder = get_reminder(db, reminder_id)

    completed_flag = fields.pop("completed", None)

    fields_changing = False

    # Plain field changes (message, due_at).
    for key, value in fields.items():
        if getattr(reminder, key) != value:
            setattr(reminder, key, value)
            fields_changing = True

    # Completion / un-completion is server-stamped, idempotent.
    if completed_flag is True and reminder.completed_at is None:
        reminder.completed_at = datetime.now(timezone.utc)
        fields_changing = True
    elif completed_flag is False and reminder.completed_at is not None:
        reminder.completed_at = None
        fields_changing = True
    # else: completed_flag is None, or matches current state -> no-op.

    if fields_changing:
        db.flush()
        db.commit()
        db.refresh(reminder)

    return reminder


def delete_reminder(db: Session, reminder_id: int) -> None:
    reminder = get_reminder(db, reminder_id)
    reminder_repo.delete(db, reminder)
    db.commit()
