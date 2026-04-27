from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.errors import conflict, not_found
from app.schemas.company import CompanyCreate, CompanyRead, CompanyUpdate
from app.services import company as company_service
from app.services.exceptions import CompanyHasApplicationsError, CompanyNotFoundError

router = APIRouter(prefix="/v1/companies", tags=["companies"])


@router.post(
    "",
    response_model=CompanyRead,
    status_code=status.HTTP_201_CREATED,
)
def create_company(
    payload: CompanyCreate,
    response: Response,
    db: Session = Depends(get_db),
) -> CompanyRead:
    company = company_service.create_company(db, **payload.model_dump())
    response.headers["Location"] = f"/v1/companies/{company.id}"
    return CompanyRead.model_validate(company)


@router.get("", response_model=list[CompanyRead])
def list_companies(
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
) -> list[CompanyRead]:
    companies = company_service.list_companies(db, limit=limit, offset=offset)
    return [CompanyRead.model_validate(c) for c in companies]


@router.get("/{company_id}", response_model=CompanyRead)
def get_company(company_id: int, db: Session = Depends(get_db)) -> CompanyRead:
    try:
        company = company_service.get_company(db, company_id)
    except CompanyNotFoundError:
        raise not_found("company_not_found", "No company exists with the given id.")
    return CompanyRead.model_validate(company)


@router.patch("/{company_id}", response_model=CompanyRead)
def update_company(
    company_id: int,
    payload: CompanyUpdate,
    db: Session = Depends(get_db),
) -> CompanyRead:
    try:
        company = company_service.update_company(
            db, company_id, payload.model_dump(exclude_unset=True)
        )
    except CompanyNotFoundError:
        raise not_found("company_not_found", "No company exists with the given id.")
    return CompanyRead.model_validate(company)


@router.delete("/{company_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_company(company_id: int, db: Session = Depends(get_db)) -> Response:
    try:
        company_service.delete_company(db, company_id)
    except CompanyNotFoundError:
        raise not_found("company_not_found", "No company exists with the given id.")
    except CompanyHasApplicationsError:
        raise conflict(
            "company_has_applications",
            "Delete the company's applications before deleting the company.",
        )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
