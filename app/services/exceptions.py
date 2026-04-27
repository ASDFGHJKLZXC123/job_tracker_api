"""Domain exceptions raised by the service layer.

Routes translate these to HTTP responses; services stay framework-agnostic.
"""


class ServiceError(Exception):
    """Base class for service-layer errors."""


class CompanyNotFoundError(ServiceError):
    pass


class CompanyHasApplicationsError(ServiceError):
    pass


class ApplicationNotFoundError(ServiceError):
    pass


class EventNotFoundError(ServiceError):
    pass


class ReminderNotFoundError(ServiceError):
    pass


class InvalidStatusTransitionError(ServiceError):
    def __init__(self, *, current: str, target: str, message: str) -> None:
        super().__init__(message)
        self.current = current
        self.target = target
        self.message = message


class StatusForbiddenOnCreateError(ServiceError):
    pass


class InvalidEventCompletionError(ServiceError):
    def __init__(self, *, message: str) -> None:
        super().__init__(message)
        self.message = message
