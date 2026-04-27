from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.errors import conflict, not_found
from app.schemas.application import (
    ApplicationCreate,
    ApplicationRead,
    ApplicationUpdate,
    StatusHistoryRead,
)
from app.services import applications as application_service
from app.services.exceptions import (
    ApplicationNotFoundError,
    CompanyNotFoundError,
    InvalidStatusTransitionError,
)


router = APIRouter(prefix="/v1/applications", tags=["applications"])


@router.post(
    "",
    response_model=ApplicationRead,
    status_code=status.HTTP_201_CREATED,
)
def create_application(
    payload: ApplicationCreate,
    response: Response,
    db: Session = Depends(get_db),
) -> ApplicationRead:
    data = payload.model_dump()
    try:
        application = application_service.create_application(db, **data)
    except CompanyNotFoundError:
        raise not_found(
            "company_not_found",
            "No company exists with the given id.",
        )
    response.headers["Location"] = f"/v1/applications/{application.id}"
    return ApplicationRead.model_validate(application)


@router.get("", response_model=list[ApplicationRead])
def list_applications(
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
) -> list[ApplicationRead]:
    applications = application_service.list_applications(
        db, limit=limit, offset=offset
    )
    return [ApplicationRead.model_validate(a) for a in applications]


@router.get("/{application_id}", response_model=ApplicationRead)
def get_application(
    application_id: int, db: Session = Depends(get_db)
) -> ApplicationRead:
    try:
        application = application_service.get_application(db, application_id)
    except ApplicationNotFoundError:
        raise not_found(
            "application_not_found",
            "No application exists with the given id.",
        )
    return ApplicationRead.model_validate(application)


@router.patch("/{application_id}", response_model=ApplicationRead)
def update_application(
    application_id: int,
    payload: ApplicationUpdate,
    db: Session = Depends(get_db),
) -> ApplicationRead:
    try:
        application = application_service.update_application(
            db, application_id, payload.model_dump(exclude_unset=True)
        )
    except ApplicationNotFoundError:
        raise not_found(
            "application_not_found",
            "No application exists with the given id.",
        )
    except InvalidStatusTransitionError as exc:
        raise conflict("invalid_status_transition", exc.message)
    return ApplicationRead.model_validate(application)


@router.delete(
    "/{application_id}", status_code=status.HTTP_204_NO_CONTENT
)
def delete_application(
    application_id: int, db: Session = Depends(get_db)
) -> Response:
    try:
        application_service.delete_application(db, application_id)
    except ApplicationNotFoundError:
        raise not_found(
            "application_not_found",
            "No application exists with the given id.",
        )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/{application_id}/status-history",
    response_model=list[StatusHistoryRead],
)
def list_status_history(
    application_id: int, db: Session = Depends(get_db)
) -> list[StatusHistoryRead]:
    try:
        application_service.get_application(db, application_id)
    except ApplicationNotFoundError:
        raise not_found(
            "application_not_found",
            "No application exists with the given id.",
        )
    history = application_service.list_status_history(db, application_id)
    return [StatusHistoryRead.model_validate(h) for h in history]
