from datetime import date
from typing import Any

from sqlalchemy.orm import Session

from app.enums import (
    TERMINAL_STATUSES,
    ApplicationSource,
    ApplicationStatus,
)
from app.models.application import Application
from app.models.status_history import StatusHistory
from app.repositories import application as application_repo
from app.services import company as company_service
from app.services.exceptions import (
    ApplicationNotFoundError,
    InvalidStatusTransitionError,
)


def _coerce_status(value: Any) -> ApplicationStatus:
    if isinstance(value, ApplicationStatus):
        return value
    return ApplicationStatus(value)


def _coerce_value(value: Any) -> Any:
    if isinstance(value, ApplicationStatus | ApplicationSource):
        return value.value
    return value


def create_application(
    db: Session,
    *,
    company_id: int,
    role_title: str,
    source: ApplicationSource | str,
    posting_url: str | None,
    salary_range: dict | None,
    applied_at: date,
) -> Application:
    company_service.get_company(db, company_id)

    application = Application(
        company_id=company_id,
        role_title=role_title,
        status=ApplicationStatus.APPLIED.value,
        source=_coerce_value(source),
        posting_url=posting_url,
        salary_range=salary_range,
        applied_at=applied_at,
    )
    db.add(application)
    db.flush()

    db.add(
        StatusHistory(
            application_id=application.id,
            old_status=None,
            new_status=ApplicationStatus.APPLIED.value,
        )
    )
    db.flush()

    db.commit()
    db.refresh(application)
    return application


def get_application(db: Session, application_id: int) -> Application:
    application = application_repo.get(db, application_id)
    if application is None:
        raise ApplicationNotFoundError(f"application {application_id} not found")
    return application


def list_applications(db: Session, *, limit: int, offset: int) -> list[Application]:
    return application_repo.list_(db, limit=limit, offset=offset)


def list_status_history(db: Session, application_id: int) -> list[StatusHistory]:
    return application_repo.list_status_history(db, application_id)


def update_application(
    db: Session,
    application_id: int,
    fields: dict,
) -> Application:
    application = get_application(db, application_id)

    new_status_raw = fields.pop("status", None)
    status_changing = False
    new_status: ApplicationStatus | None = None
    current_status = ApplicationStatus(application.status)

    if new_status_raw is not None:
        new_status = _coerce_status(new_status_raw)
        if new_status != current_status:
            if current_status in TERMINAL_STATUSES:
                raise InvalidStatusTransitionError(
                    current=current_status.value,
                    target=new_status.value,
                    message=(
                        f"Cannot transition from terminal status "
                        f"'{current_status.value}'."
                    ),
                )
            status_changing = True

    fields_changing = False
    for key, value in fields.items():
        coerced = _coerce_value(value)
        if getattr(application, key) != coerced:
            setattr(application, key, coerced)
            fields_changing = True

    if status_changing:
        application.status = new_status.value  # type: ignore[union-attr]
        db.add(
            StatusHistory(
                application_id=application.id,
                old_status=current_status.value,
                new_status=new_status.value,  # type: ignore[union-attr]
            )
        )

    if status_changing or fields_changing:
        db.flush()
        db.commit()
        db.refresh(application)

    return application


def delete_application(db: Session, application_id: int) -> None:
    application = get_application(db, application_id)
    db.delete(application)
    db.flush()
    db.commit()
