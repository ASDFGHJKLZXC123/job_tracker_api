from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class CompanyCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=255)
    website: str | None = Field(default=None, max_length=2048)
    careers_url: str | None = Field(default=None, max_length=2048)
    notes: str | None = None


class CompanyUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=255)
    website: str | None = Field(default=None, max_length=2048)
    careers_url: str | None = Field(default=None, max_length=2048)
    notes: str | None = None


class CompanyRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    website: str | None = None
    careers_url: str | None = None
    notes: str | None = None
    created_at: datetime
    updated_at: datetime
