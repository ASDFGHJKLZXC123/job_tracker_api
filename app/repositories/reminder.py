from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.reminder import Reminder


def get(db: Session, reminder_id: int) -> Reminder | None:
    return db.get(Reminder, reminder_id)


def list_for_application(db: Session, application_id: int) -> list[Reminder]:
    stmt = (
        select(Reminder)
        .where(Reminder.application_id == application_id)
        .order_by(Reminder.due_at.asc(), Reminder.id.asc())
    )
    return list(db.scalars(stmt))


def list_all(db: Session, *, limit: int, offset: int) -> list[Reminder]:
    stmt = (
        select(Reminder)
        .order_by(Reminder.due_at.asc(), Reminder.id.asc())
        .limit(limit)
        .offset(offset)
    )
    return list(db.scalars(stmt))


def list_actionable(db: Session) -> list[Reminder]:
    """Incomplete reminders whose due_at has already passed (or is now).

    Uses ``func.now()`` so the comparison happens server-side in UTC.
    No pagination per spec — the actionable workload is bounded.
    """
    stmt = (
        select(Reminder)
        .where(Reminder.completed_at.is_(None))
        .where(Reminder.due_at <= func.now())
        .order_by(Reminder.due_at.asc(), Reminder.id.asc())
    )
    return list(db.scalars(stmt))


def create(
    db: Session,
    *,
    application_id: int,
    due_at: datetime,
    message: str,
) -> Reminder:
    reminder = Reminder(
        application_id=application_id,
        due_at=due_at,
        message=message,
    )
    db.add(reminder)
    db.flush()
    db.refresh(reminder)
    return reminder


def update(db: Session, reminder: Reminder, fields: dict) -> Reminder:
    for key, value in fields.items():
        setattr(reminder, key, value)
    db.flush()
    db.refresh(reminder)
    return reminder


def delete(db: Session, reminder: Reminder) -> None:
    db.delete(reminder)
    db.flush()
