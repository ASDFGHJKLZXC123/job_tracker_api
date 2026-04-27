from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.enums import ApplicationSource, ApplicationStatus


class SalaryRange(BaseModel):
    model_config = ConfigDict(extra="forbid")

    min: int | None = Field(default=None, ge=0)
    max: int | None = Field(default=None, ge=0)
    currency: str = Field(min_length=3, max_length=3)

    @field_validator("currency")
    @classmethod
    def _currency_uppercase(cls, v: str) -> str:
        if not v.isalpha() or v != v.upper():
            raise ValueError("currency must be a 3-letter uppercase code (e.g., USD)")
        return v

    @model_validator(mode="after")
    def _check_min_le_max(self) -> "SalaryRange":
        if self.min is not None and self.max is not None and self.min > self.max:
            raise ValueError("min must be less than or equal to max")
        return self


def _reject_future_date(v: date | None) -> date | None:
    if v is not None and v > date.today():
        raise ValueError("must not be in the future")
    return v


class ApplicationCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    company_id: int
    role_title: str = Field(min_length=1, max_length=255)
    source: ApplicationSource
    posting_url: str | None = Field(default=None, max_length=2048)
    salary_range: SalaryRange | None = None
    applied_at: date

    @field_validator("applied_at")
    @classmethod
    def _applied_at_not_future(cls, v: date) -> date:
        return _reject_future_date(v)


class ApplicationUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role_title: str | None = Field(default=None, min_length=1, max_length=255)
    status: ApplicationStatus | None = None
    source: ApplicationSource | None = None
    posting_url: str | None = Field(default=None, max_length=2048)
    salary_range: SalaryRange | None = None
    applied_at: date | None = None

    @field_validator("applied_at")
    @classmethod
    def _applied_at_not_future(cls, v: date | None) -> date | None:
        return _reject_future_date(v)


class ApplicationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    company_id: int
    role_title: str
    status: ApplicationStatus
    source: ApplicationSource
    posting_url: str | None
    salary_range: SalaryRange | None
    applied_at: date
    created_at: datetime
    updated_at: datetime


class StatusHistoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    old_status: ApplicationStatus | None
    new_status: ApplicationStatus
    changed_at: datetime
