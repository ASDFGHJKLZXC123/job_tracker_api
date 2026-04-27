from sqlalchemy.orm import Session

from app.models.company import Company
from app.repositories import application as application_repo
from app.repositories import company as company_repo
from app.services.exceptions import CompanyHasApplicationsError, CompanyNotFoundError


def create_company(
    db: Session,
    *,
    name: str,
    website: str | None,
    careers_url: str | None,
    notes: str | None,
) -> Company:
    company = company_repo.create(
        db, name=name, website=website, careers_url=careers_url, notes=notes
    )
    db.commit()
    db.refresh(company)
    return company


def get_company(db: Session, company_id: int) -> Company:
    company = company_repo.get(db, company_id)
    if company is None:
        raise CompanyNotFoundError(f"company {company_id} not found")
    return company


def list_companies(db: Session, *, limit: int, offset: int) -> list[Company]:
    return company_repo.list_(db, limit=limit, offset=offset)


def update_company(db: Session, company_id: int, fields: dict) -> Company:
    company = get_company(db, company_id)
    if not fields:
        return company
    company_repo.update(db, company, fields)
    db.commit()
    db.refresh(company)
    return company


def delete_company(db: Session, company_id: int) -> None:
    company = get_company(db, company_id)
    if application_repo.count_for_company(db, company_id) > 0:
        raise CompanyHasApplicationsError(
            f"company {company_id} has applications"
        )
    company_repo.delete(db, company)
    db.commit()
