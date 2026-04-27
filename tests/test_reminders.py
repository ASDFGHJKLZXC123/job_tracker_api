from datetime import date, datetime, timedelta, timezone

import pytest

from app.enums import ApplicationSource
from app.repositories import reminder as reminder_repo
from app.services import applications as application_service
from app.services import company as company_service
from app.services import reminders as reminder_service
from app.services.exceptions import (
    ApplicationNotFoundError,
    ReminderNotFoundError,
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


def _reminder(db, *, application=None, **overrides):
    if application is None:
        application = _application(db)
    fields = dict(
        application_id=application.id,
        due_at=_now() + timedelta(days=1),
        message="Follow up with recruiter",
    )
    fields.update(overrides)
    return reminder_service.create_reminder(db, **fields)


# ---------- service: create ----------


def test_create_reminder_under_unknown_application_raises(db):
    with pytest.raises(ApplicationNotFoundError):
        reminder_service.create_reminder(
            db,
            application_id=99999,
            due_at=_now() + timedelta(days=1),
            message="Should not work",
        )


def test_create_reminder_persists_fields_without_completed_at(db):
    application = _application(db)
    due = _now() + timedelta(days=2)
    reminder = reminder_service.create_reminder(
        db,
        application_id=application.id,
        due_at=due,
        message="Send thank-you note",
    )
    assert reminder.id is not None
    assert reminder.application_id == application.id
    assert reminder.due_at == due
    assert reminder.message == "Send thank-you note"
    # Server must NOT auto-stamp completion on create.
    assert reminder.completed_at is None
    assert reminder.created_at is not None
    assert reminder.updated_at is not None


def test_create_application_does_not_auto_create_reminder(db):
    application = _application(db)
    # Spec is explicit: there are no auto-reminders in core.
    assert reminder_repo.list_for_application(db, application.id) == []


# ---------- service: list ----------


def test_list_for_application_orders_by_due_at_asc(db):
    application = _application(db)
    base = _now() + timedelta(days=1)
    later = _reminder(
        db, application=application, due_at=base + timedelta(days=2)
    )
    earlier = _reminder(db, application=application, due_at=base)
    middle = _reminder(
        db, application=application, due_at=base + timedelta(days=1)
    )

    rows = reminder_service.list_reminders_for_application(
        db, application.id
    )
    assert [r.id for r in rows] == [earlier.id, middle.id, later.id]


def test_list_for_application_under_unknown_application_raises(db):
    with pytest.raises(ApplicationNotFoundError):
        reminder_service.list_reminders_for_application(db, 99999)


def test_list_actionable_excludes_future_due(db):
    application = _application(db)
    past = _reminder(
        db, application=application, due_at=_now() - timedelta(hours=1)
    )
    _future = _reminder(
        db, application=application, due_at=_now() + timedelta(days=2)
    )

    rows = reminder_service.list_actionable_reminders(db)
    assert [r.id for r in rows] == [past.id]


def test_list_actionable_excludes_completed(db):
    application = _application(db)
    pending = _reminder(
        db, application=application, due_at=_now() - timedelta(hours=2)
    )
    completed = _reminder(
        db, application=application, due_at=_now() - timedelta(hours=1)
    )
    reminder_service.update_reminder(db, completed.id, {"completed": True})

    rows = reminder_service.list_actionable_reminders(db)
    assert [r.id for r in rows] == [pending.id]


def test_list_actionable_orders_by_due_at_asc(db):
    application = _application(db)
    later = _reminder(
        db, application=application, due_at=_now() - timedelta(minutes=10)
    )
    earlier = _reminder(
        db, application=application, due_at=_now() - timedelta(hours=2)
    )

    rows = reminder_service.list_actionable_reminders(db)
    assert [r.id for r in rows] == [earlier.id, later.id]


# ---------- service: complete / uncomplete ----------


def test_complete_stamps_completed_at(db):
    reminder = _reminder(db)
    assert reminder.completed_at is None
    updated = reminder_service.update_reminder(
        db, reminder.id, {"completed": True}
    )
    assert updated.completed_at is not None
    # tz-aware UTC stamp
    assert updated.completed_at.tzinfo is not None


def test_complete_is_idempotent_preserves_completed_at(db):
    reminder = _reminder(db)
    first = reminder_service.update_reminder(
        db, reminder.id, {"completed": True}
    )
    first_completed_at = first.completed_at
    assert first_completed_at is not None

    # Repeat — must NOT rewrite completed_at.
    second = reminder_service.update_reminder(
        db, reminder.id, {"completed": True}
    )
    assert second.completed_at == first_completed_at


def test_uncomplete_clears_completed_at(db):
    reminder = _reminder(db)
    completed = reminder_service.update_reminder(
        db, reminder.id, {"completed": True}
    )
    assert completed.completed_at is not None

    uncompleted = reminder_service.update_reminder(
        db, reminder.id, {"completed": False}
    )
    assert uncompleted.completed_at is None


def test_uncomplete_is_idempotent_when_already_incomplete(db):
    reminder = _reminder(db)
    assert reminder.completed_at is None

    original_updated_at = reminder.updated_at
    result = reminder_service.update_reminder(
        db, reminder.id, {"completed": False}
    )
    # Already-incomplete + completed=False is a pure no-op: updated_at must
    # be preserved (no UPDATE issued).
    assert result.completed_at is None
    assert result.updated_at == original_updated_at


# ---------- service: edit fields ----------


def test_update_message(db):
    reminder = _reminder(db)
    updated = reminder_service.update_reminder(
        db, reminder.id, {"message": "Different reminder text"}
    )
    assert updated.message == "Different reminder text"


def test_update_due_at(db):
    reminder = _reminder(db)
    new_due = _now() + timedelta(days=5)
    updated = reminder_service.update_reminder(
        db, reminder.id, {"due_at": new_due}
    )
    assert updated.due_at == new_due


def test_noop_patch_preserves_updated_at(db):
    reminder = _reminder(db)
    original_updated_at = reminder.updated_at
    original_message = reminder.message
    original_due_at = reminder.due_at

    # Patch with the exact same values: nothing changes.
    result = reminder_service.update_reminder(
        db,
        reminder.id,
        {"message": original_message, "due_at": original_due_at},
    )
    assert result.updated_at == original_updated_at


def test_empty_patch_preserves_updated_at(db):
    reminder = _reminder(db)
    original_updated_at = reminder.updated_at

    result = reminder_service.update_reminder(db, reminder.id, {})
    assert result.updated_at == original_updated_at


def test_update_unknown_reminder_raises(db):
    with pytest.raises(ReminderNotFoundError):
        reminder_service.update_reminder(db, 99999, {"message": "nope"})


# ---------- service: delete ----------


def test_delete_reminder_removes_row(db):
    reminder = _reminder(db)
    reminder_service.delete_reminder(db, reminder.id)
    assert reminder_repo.get(db, reminder.id) is None


def test_delete_unknown_reminder_raises(db):
    with pytest.raises(ReminderNotFoundError):
        reminder_service.delete_reminder(db, 99999)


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


def test_post_reminder_returns_201_with_location_header(client, db):
    application_id = _create_application_via_api(client, db)
    due = (_now() + timedelta(days=1)).isoformat()
    response = client.post(
        f"/v1/applications/{application_id}/reminders",
        json={"due_at": due, "message": "Send follow-up email"},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["application_id"] == application_id
    assert body["message"] == "Send follow-up email"
    assert body["completed_at"] is None
    assert response.headers["location"] == f"/v1/reminders/{body['id']}"


def test_post_reminder_under_unknown_application_returns_404(client):
    due = (_now() + timedelta(days=1)).isoformat()
    response = client.post(
        "/v1/applications/99999/reminders",
        json={"due_at": due, "message": "x"},
    )
    assert response.status_code == 404
    body = response.json()
    assert body["error"] == "application_not_found"
    assert body["status"] == 404


def test_post_reminder_rejects_application_id_in_body(client, db):
    application_id = _create_application_via_api(client, db)
    due = (_now() + timedelta(days=1)).isoformat()
    response = client.post(
        f"/v1/applications/{application_id}/reminders",
        json={
            "application_id": 999,  # extra="forbid" must reject this
            "due_at": due,
            "message": "x",
        },
    )
    assert response.status_code == 422
    body = response.json()
    assert body["error"] == "validation_error"
    assert isinstance(body["errors"], list) and body["errors"]


def test_post_reminder_rejects_completed_at_in_body(client, db):
    application_id = _create_application_via_api(client, db)
    due = (_now() + timedelta(days=1)).isoformat()
    response = client.post(
        f"/v1/applications/{application_id}/reminders",
        json={
            "due_at": due,
            "message": "x",
            "completed_at": _now().isoformat(),  # not allowed on create
        },
    )
    assert response.status_code == 422
    body = response.json()
    assert body["error"] == "validation_error"


def test_post_reminder_rejects_empty_message(client, db):
    application_id = _create_application_via_api(client, db)
    due = (_now() + timedelta(days=1)).isoformat()
    response = client.post(
        f"/v1/applications/{application_id}/reminders",
        json={"due_at": due, "message": ""},
    )
    assert response.status_code == 422


def test_get_reminders_due_invalid_returns_422(client):
    response = client.get("/v1/reminders?due=upcoming")
    assert response.status_code == 422
    body = response.json()
    assert body["error"] == "validation_error"


def test_get_reminders_due_actionable_returns_only_actionable(client, db):
    application_id = _create_application_via_api(client, db)
    # past-due, incomplete -> actionable
    past_resp = client.post(
        f"/v1/applications/{application_id}/reminders",
        json={
            "due_at": (_now() - timedelta(hours=1)).isoformat(),
            "message": "past due",
        },
    )
    assert past_resp.status_code == 201
    past_id = past_resp.json()["id"]
    # future-due, incomplete -> NOT actionable
    future_resp = client.post(
        f"/v1/applications/{application_id}/reminders",
        json={
            "due_at": (_now() + timedelta(days=2)).isoformat(),
            "message": "future",
        },
    )
    assert future_resp.status_code == 201

    response = client.get("/v1/reminders?due=actionable")
    assert response.status_code == 200
    rows = response.json()
    assert [r["id"] for r in rows] == [past_id]


def test_get_reminders_default_returns_all_with_pagination(client, db):
    application_id = _create_application_via_api(client, db)
    base = _now() + timedelta(hours=1)
    for offset in range(3):
        client.post(
            f"/v1/applications/{application_id}/reminders",
            json={
                "due_at": (base + timedelta(hours=offset)).isoformat(),
                "message": f"r{offset}",
            },
        )

    response = client.get("/v1/reminders?limit=50&offset=0")
    assert response.status_code == 200
    rows = response.json()
    assert len(rows) == 3


def test_patch_reminder_complete_idempotent_via_api(client, db):
    application_id = _create_application_via_api(client, db)
    create = client.post(
        f"/v1/applications/{application_id}/reminders",
        json={
            "due_at": (_now() + timedelta(days=1)).isoformat(),
            "message": "follow up",
        },
    )
    reminder_id = create.json()["id"]

    first = client.patch(
        f"/v1/reminders/{reminder_id}", json={"completed": True}
    )
    assert first.status_code == 200
    first_completed_at = first.json()["completed_at"]
    assert first_completed_at is not None

    # Repeat — completed_at must NOT change.
    second = client.patch(
        f"/v1/reminders/{reminder_id}", json={"completed": True}
    )
    assert second.status_code == 200
    assert second.json()["completed_at"] == first_completed_at


def test_patch_reminder_uncomplete_clears_completed_at_via_api(client, db):
    application_id = _create_application_via_api(client, db)
    create = client.post(
        f"/v1/applications/{application_id}/reminders",
        json={
            "due_at": (_now() + timedelta(days=1)).isoformat(),
            "message": "follow up",
        },
    )
    reminder_id = create.json()["id"]

    completed = client.patch(
        f"/v1/reminders/{reminder_id}", json={"completed": True}
    )
    assert completed.json()["completed_at"] is not None

    uncompleted = client.patch(
        f"/v1/reminders/{reminder_id}", json={"completed": False}
    )
    assert uncompleted.status_code == 200
    assert uncompleted.json()["completed_at"] is None


def test_patch_unknown_reminder_returns_404(client):
    response = client.patch(
        "/v1/reminders/99999", json={"message": "anything"}
    )
    assert response.status_code == 404
    body = response.json()
    assert body["error"] == "reminder_not_found"
    assert body["status"] == 404


def test_delete_reminder_returns_204(client, db):
    application_id = _create_application_via_api(client, db)
    create = client.post(
        f"/v1/applications/{application_id}/reminders",
        json={
            "due_at": (_now() + timedelta(days=1)).isoformat(),
            "message": "follow up",
        },
    )
    reminder_id = create.json()["id"]

    response = client.delete(f"/v1/reminders/{reminder_id}")
    assert response.status_code == 204
    # body is empty
    assert response.content == b""


def test_delete_unknown_reminder_returns_404(client):
    response = client.delete("/v1/reminders/99999")
    assert response.status_code == 404
    body = response.json()
    assert body["error"] == "reminder_not_found"


def test_get_application_reminders_under_unknown_application_returns_404(
    client,
):
    response = client.get("/v1/applications/99999/reminders")
    assert response.status_code == 404
    body = response.json()
    assert body["error"] == "application_not_found"


def test_get_application_reminders_returns_list_ordered(client, db):
    application_id = _create_application_via_api(client, db)
    base = _now() + timedelta(days=1)
    later = client.post(
        f"/v1/applications/{application_id}/reminders",
        json={
            "due_at": (base + timedelta(days=2)).isoformat(),
            "message": "later",
        },
    ).json()
    earlier = client.post(
        f"/v1/applications/{application_id}/reminders",
        json={"due_at": base.isoformat(), "message": "earlier"},
    ).json()

    response = client.get(f"/v1/applications/{application_id}/reminders")
    assert response.status_code == 200
    rows = response.json()
    assert [r["id"] for r in rows] == [earlier["id"], later["id"]]
