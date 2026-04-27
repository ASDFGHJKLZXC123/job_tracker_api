from datetime import date, datetime, timedelta, timezone

import pytest

from app.enums import ApplicationSource, EventKind
from app.services import applications as application_service
from app.services import company as company_service
from app.services import events as event_service
from app.services.exceptions import (
    ApplicationNotFoundError,
    EventNotFoundError,
    InvalidEventCompletionError,
)


# ---------- helpers ----------


def _company(db, **overrides):
    fields = dict(name="Acme", website=None, careers_url=None, notes=None)
    fields.update(overrides)
    return company_service.create_company(db, **fields)


def _application(db, *, company=None, **overrides):
    if company is None:
        company = _company(db)
    fields = dict(
        company_id=company.id,
        role_title="Backend Engineer",
        source=ApplicationSource.REFERRAL,
        posting_url=None,
        salary_range=None,
        applied_at=date.today(),
    )
    fields.update(overrides)
    return application_service.create_application(db, **fields)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _event(db, *, application=None, **overrides):
    if application is None:
        application = _application(db)
    fields = dict(
        application_id=application.id,
        kind=EventKind.PHONE_SCREEN,
        scheduled_at=_now() + timedelta(days=1),
        completed_at=None,
        notes=None,
    )
    fields.update(overrides)
    return event_service.create_event(db, **fields)


# ---------- service: create ----------


def test_create_event_under_unknown_application_raises(db):
    with pytest.raises(ApplicationNotFoundError):
        event_service.create_event(
            db,
            application_id=99999,
            kind=EventKind.PHONE_SCREEN,
            scheduled_at=_now() + timedelta(days=1),
            completed_at=None,
            notes=None,
        )


def test_create_event_persists_fields(db):
    application = _application(db)
    scheduled = _now() + timedelta(days=2)
    event = event_service.create_event(
        db,
        application_id=application.id,
        kind=EventKind.TECHNICAL,
        scheduled_at=scheduled,
        completed_at=None,
        notes="Coderpad link sent",
    )
    assert event.id is not None
    assert event.application_id == application.id
    assert event.kind == EventKind.TECHNICAL.value
    assert event.scheduled_at == scheduled
    assert event.completed_at is None
    assert event.notes == "Coderpad link sent"
    assert event.created_at is not None
    assert event.updated_at is not None


def test_create_event_rejects_completed_at_before_scheduled_at(db):
    application = _application(db)
    scheduled = _now() + timedelta(days=1)
    with pytest.raises(InvalidEventCompletionError):
        event_service.create_event(
            db,
            application_id=application.id,
            kind=EventKind.PHONE_SCREEN,
            scheduled_at=scheduled,
            completed_at=scheduled - timedelta(hours=1),
            notes=None,
        )


def test_create_event_rejects_future_completed_at(db):
    application = _application(db)
    scheduled = _now() - timedelta(days=2)
    with pytest.raises(InvalidEventCompletionError):
        event_service.create_event(
            db,
            application_id=application.id,
            kind=EventKind.PHONE_SCREEN,
            scheduled_at=scheduled,
            completed_at=_now() + timedelta(days=1),
            notes=None,
        )


# ---------- service: list ----------


def test_list_events_orders_by_scheduled_at_asc(db):
    application = _application(db)
    base = _now() + timedelta(days=1)
    later = _event(
        db, application=application, scheduled_at=base + timedelta(days=2)
    )
    earlier = _event(db, application=application, scheduled_at=base)
    middle = _event(
        db, application=application, scheduled_at=base + timedelta(days=1)
    )

    rows = event_service.list_events_for_application(db, application.id)
    assert [r.id for r in rows] == [earlier.id, middle.id, later.id]


# ---------- service: update ----------


def test_update_event_rejects_completed_at_before_scheduled_at(db):
    application = _application(db)
    scheduled = _now() + timedelta(days=1)
    event = _event(db, application=application, scheduled_at=scheduled)
    with pytest.raises(InvalidEventCompletionError):
        event_service.update_event(
            db, event.id, {"completed_at": scheduled - timedelta(hours=1)}
        )


def test_update_event_rejects_future_completed_at(db):
    application = _application(db)
    past = _now() - timedelta(days=2)
    event = _event(db, application=application, scheduled_at=past)
    with pytest.raises(InvalidEventCompletionError):
        event_service.update_event(
            db, event.id, {"completed_at": _now() + timedelta(days=1)}
        )


def test_update_event_can_set_completed_at(db):
    application = _application(db)
    past_scheduled = _now() - timedelta(days=2)
    event = _event(db, application=application, scheduled_at=past_scheduled)
    completed = _now() - timedelta(hours=1)
    updated = event_service.update_event(
        db, event.id, {"completed_at": completed}
    )
    assert updated.completed_at == completed


def test_update_event_can_clear_completed_at(db):
    application = _application(db)
    past_scheduled = _now() - timedelta(days=2)
    completed = _now() - timedelta(hours=1)
    event = _event(
        db,
        application=application,
        scheduled_at=past_scheduled,
        completed_at=completed,
    )
    updated = event_service.update_event(
        db, event.id, {"completed_at": None}
    )
    assert updated.completed_at is None


def test_update_unknown_event_raises(db):
    with pytest.raises(EventNotFoundError):
        event_service.update_event(db, 99999, {"notes": "nope"})


# ---------- route smoke tests ----------


def _create_application_via_api(client, db):
    company = _company(db)
    response = client.post(
        "/v1/applications",
        json={
            "company_id": company.id,
            "role_title": "Backend Engineer",
            "source": "referral",
            "applied_at": date.today().isoformat(),
        },
    )
    assert response.status_code == 201
    return response.json()["id"]


def test_post_event_returns_201_with_location_header(client, db):
    application_id = _create_application_via_api(client, db)
    scheduled = (_now() + timedelta(days=1)).isoformat()
    response = client.post(
        f"/v1/applications/{application_id}/events",
        json={
            "kind": "phone_screen",
            "scheduled_at": scheduled,
            "notes": "Initial recruiter call",
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert body["kind"] == "phone_screen"
    assert body["application_id"] == application_id
    assert response.headers["location"] == f"/v1/events/{body['id']}"


def test_post_event_rejects_unknown_field(client, db):
    application_id = _create_application_via_api(client, db)
    scheduled = (_now() + timedelta(days=1)).isoformat()
    response = client.post(
        f"/v1/applications/{application_id}/events",
        json={
            "kind": "phone_screen",
            "scheduled_at": scheduled,
            "secret_field": "rejected",
        },
    )
    assert response.status_code == 422
    body = response.json()
    assert body["error"] == "validation_error"
    assert isinstance(body["errors"], list) and body["errors"]


def test_post_event_under_unknown_application_returns_404(client):
    scheduled = (_now() + timedelta(days=1)).isoformat()
    response = client.post(
        "/v1/applications/99999/events",
        json={"kind": "phone_screen", "scheduled_at": scheduled},
    )
    assert response.status_code == 404
    body = response.json()
    assert body["error"] == "application_not_found"
    assert body["status"] == 404


def test_get_event_not_found_returns_404_envelope(client):
    response = client.get("/v1/events/99999")
    assert response.status_code == 404
    body = response.json()
    assert body["error"] == "event_not_found"
    assert body["status"] == 404


def test_patch_event_happy_path(client, db):
    application_id = _create_application_via_api(client, db)
    scheduled = (_now() + timedelta(days=1)).isoformat()
    create = client.post(
        f"/v1/applications/{application_id}/events",
        json={"kind": "phone_screen", "scheduled_at": scheduled},
    )
    event_id = create.json()["id"]

    response = client.patch(
        f"/v1/events/{event_id}",
        json={"notes": "Rescheduled to next week"},
    )
    assert response.status_code == 200
    assert response.json()["notes"] == "Rescheduled to next week"
