"""Application-domain enums.

Stored as plain strings in the DB (not native PG enums) for migration simplicity.
"""
import enum


class ApplicationStatus(str, enum.Enum):
    APPLIED = "applied"
    SCREENING = "screening"
    TECHNICAL = "technical"
    ONSITE = "onsite"
    OFFER = "offer"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    WITHDRAWN = "withdrawn"
    GHOSTED = "ghosted"


ACTIVE_STATUSES: frozenset[ApplicationStatus] = frozenset(
    {
        ApplicationStatus.APPLIED,
        ApplicationStatus.SCREENING,
        ApplicationStatus.TECHNICAL,
        ApplicationStatus.ONSITE,
        ApplicationStatus.OFFER,
    }
)


TERMINAL_STATUSES: frozenset[ApplicationStatus] = frozenset(
    {
        ApplicationStatus.ACCEPTED,
        ApplicationStatus.REJECTED,
        ApplicationStatus.WITHDRAWN,
        ApplicationStatus.GHOSTED,
    }
)


class ApplicationSource(str, enum.Enum):
    COMPANY_SITE = "company_site"
    LINKEDIN = "linkedin"
    REFERRAL = "referral"
    RECRUITER = "recruiter"
    OTHER = "other"


class EventKind(str, enum.Enum):
    RECRUITER_CALL = "recruiter_call"
    PHONE_SCREEN = "phone_screen"
    TECHNICAL = "technical"
    ONSITE = "onsite"
    TAKE_HOME = "take_home"
    OFFER_CALL = "offer_call"
    OTHER = "other"
