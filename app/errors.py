"""HTTP error envelope helpers and FastAPI exception handlers."""
from fastapi import HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException


class APIError(HTTPException):
    def __init__(self, *, status_code: int, error: str, message: str, extra: dict | None = None) -> None:
        detail: dict = {"error": error, "message": message, "status": status_code}
        if extra:
            detail.update(extra)
        super().__init__(status_code=status_code, detail=detail)


def not_found(error: str, message: str) -> APIError:
    return APIError(status_code=404, error=error, message=message)


def conflict(error: str, message: str) -> APIError:
    return APIError(status_code=409, error=error, message=message)


def bad_request(error: str, message: str) -> APIError:
    return APIError(status_code=400, error=error, message=message)


async def http_exception_handler(_: Request, exc: StarletteHTTPException) -> JSONResponse:
    if isinstance(exc.detail, dict) and "error" in exc.detail:
        return JSONResponse(status_code=exc.status_code, content=exc.detail)
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": "http_error",
            "message": str(exc.detail),
            "status": exc.status_code,
        },
    )


async def validation_exception_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
    errors = []
    for err in exc.errors():
        loc = err.get("loc", ())
        field = ".".join(str(p) for p in loc[1:]) if len(loc) > 1 else ".".join(str(p) for p in loc)
        errors.append({"field": field, "message": err.get("msg", "Invalid value.")})
    return JSONResponse(
        status_code=422,
        content={
            "error": "validation_error",
            "message": "Request validation failed.",
            "status": 422,
            "errors": errors,
        },
    )


def register_exception_handlers(app) -> None:
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
