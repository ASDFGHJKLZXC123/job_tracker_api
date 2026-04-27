from fastapi import FastAPI

from app.errors import register_exception_handlers
from app.routes.applications import router as applications_router
from app.routes.companies import router as companies_router
from app.routes.events import (
    application_events_router,
    events_router,
)
from app.routes.reminders import (
    application_reminders_router,
    reminders_router,
)


def create_app() -> FastAPI:
    app = FastAPI(
        title="Job Application Tracker API",
        version="0.1.0",
        description="Self-hosted REST API for tracking job applications, companies, "
        "interview events, status history, and follow-up reminders.",
    )

    register_exception_handlers(app)

    @app.get("/health", tags=["health"])
    def health() -> dict[str, str]:
        return {"status": "ok"}

    app.include_router(companies_router)
    app.include_router(applications_router)
    app.include_router(application_events_router)
    app.include_router(events_router)
    app.include_router(application_reminders_router)
    app.include_router(reminders_router)

    return app


app = create_app()
