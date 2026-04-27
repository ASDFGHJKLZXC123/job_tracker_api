from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.company import Company


def create(
    db: Session,
    *,
    name: str,
    website: str | None,
    careers_url: str | None,
    notes: str | None,
) -> Company:
    company = Company(
        name=name, website=website, careers_url=careers_url, notes=notes
    )
    db.add(company)
    db.flush()
    db.refresh(company)
    return company


def get(db: Session, company_id: int) -> Company | None:
    return db.get(Company, company_id)


def list_(db: Session, *, limit: int, offset: int) -> list[Company]:
    stmt = (
        select(Company)
        .order_by(Company.created_at.desc(), Company.id.desc())
        .limit(limit)
        .offset(offset)
    )
    return list(db.scalars(stmt))


def update(db: Session, company: Company, fields: dict) -> Company:
    for key, value in fields.items():
        setattr(company, key, value)
    db.flush()
    db.refresh(company)
    return company


def delete(db: Session, company: Company) -> None:
    db.delete(company)
    db.flush()
