from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.application import Application
from app.models.status_history import StatusHistory


def get(db: Session, application_id: int) -> Application | None:
    return db.get(Application, application_id)


def list_(db: Session, *, limit: int, offset: int) -> list[Application]:
    stmt = (
        select(Application)
        .order_by(
            Application.applied_at.desc(),
            Application.created_at.desc(),
            Application.id.desc(),
        )
        .limit(limit)
        .offset(offset)
    )
    return list(db.scalars(stmt))


def list_status_history(db: Session, application_id: int) -> list[StatusHistory]:
    stmt = (
        select(StatusHistory)
        .where(StatusHistory.application_id == application_id)
        .order_by(StatusHistory.changed_at.asc(), StatusHistory.id.asc())
    )
    return list(db.scalars(stmt))


def count_for_company(db: Session, company_id: int) -> int:
    return (
        db.scalar(
            select(func.count())
            .select_from(Application)
            .where(Application.company_id == company_id)
        )
        or 0
    )
