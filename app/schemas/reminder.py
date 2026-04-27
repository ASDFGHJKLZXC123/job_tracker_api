from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


def _require_tzaware(v: datetime | None) -> datetime | None:
    if v is None:
        return v
    if v.tzinfo is None or v.tzinfo.utcoffset(v) is None:
        raise ValueError("must be a timezone-aware datetime")
    return v


class ReminderCreate(BaseModel):
    """Create payload for a reminder.

    `application_id` comes from the URL path and is not accepted in the body.
    `completed_at` is server-stamped and is not accepted in the body.
    """

    model_config = ConfigDict(extra="forbid")

    due_at: datetime
    message: str = Field(min_length=1, max_length=1024)

    @field_validator("due_at")
    @classmethod
    def _due_at_tzaware(cls, v: datetime) -> datetime:
        return _require_tzaware(v)


class ReminderUpdate(BaseModel):
    """Patch payload for a reminder.

    `completed` is a separate boolean flag for the complete/uncomplete
    operation. Client-supplied `completed_at` is intentionally not accepted.
    """

    model_config = ConfigDict(extra="forbid")

    message: str | None = Field(default=None, min_length=1, max_length=1024)
    due_at: datetime | None = None
    completed: bool | None = None

    @field_validator("due_at")
    @classmethod
    def _due_at_tzaware(cls, v: datetime | None) -> datetime | None:
        return _require_tzaware(v)


class ReminderRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    application_id: int
    due_at: datetime
    message: str
    completed_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
