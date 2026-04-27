from datetime import date, timedelta

import pytest

from app.enums import ApplicationSource, ApplicationStatus
from app.models.status_history import StatusHistory
from app.services import applications as application_service
from app.services import company as company_service
from app.services.exceptions import (
    ApplicationNotFoundError,
    CompanyHasApplicationsError,
    CompanyNotFoundError,
    InvalidStatusTransitionError,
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


def _history_for(db, application_id) -> list[StatusHistory]:
    return application_service.list_status_history(db, application_id)


# ---------- create ----------


def test_create_application_starts_as_applied(db):
    app = _application(db)
    assert app.status == ApplicationStatus.APPLIED.value
    assert app.id is not None


def test_create_application_writes_initial_status_history_row(db):
    app = _application(db)
    history = _history_for(db, app.id)
    assert len(history) == 1
    assert history[0].old_status is None
    assert history[0].new_status == ApplicationStatus.APPLIED.value
    assert history[0].changed_at is not None


def test_create_application_with_unknown_company_raises(db):
    with pytest.raises(CompanyNotFoundError):
        application_service.create_application(
            db,
            company_id=99999,
            role_title="X",
            source=ApplicationSource.OTHER,
            posting_url=None,
            salary_range=None,
            applied_at=date.today(),
        )


def test_create_application_persists_salary_range_dict(db):
    app = _application(
        db,
        salary_range={"min": 130000, "max": 160000, "currency": "USD"},
    )
    assert app.salary_range == {"min": 130000, "max": 160000, "currency": "USD"}


# ---------- list ----------


def test_list_applications_orders_by_applied_at_then_created(db):
    company = _company(db)
    today = date.today()
    a = _application(db, company=company, applied_at=today - timedelta(days=2))
    b = _application(db, company=company, applied_at=today - timedelta(days=1))
    c = _application(db, company=company, applied_at=today)
    rows = application_service.list_applications(db, limit=50, offset=0)
    assert [r.id for r in rows[:3]] == [c.id, b.id, a.id]


# ---------- update / status transitions ----------


def test_update_non_status_field_does_not_write_history(db):
    app = _application(db, role_title="Original")
    application_service.update_application(
        db, app.id, {"role_title": "Updated"}
    )
    history = _history_for(db, app.id)
    assert len(history) == 1


def test_update_to_same_status_writes_no_history_and_no_updated_at_bump(db):
    app = _application(db)
    before = app.updated_at
    result = application_service.update_application(
        db, app.id, {"status": ApplicationStatus.APPLIED}
    )
    history = _history_for(db, app.id)
    assert len(history) == 1
    assert result.updated_at == before


def test_update_to_different_active_status_writes_one_history_row(db):
    app = _application(db)
    application_service.update_application(
        db, app.id, {"status": ApplicationStatus.SCREENING}
    )
    history = _history_for(db, app.id)
    assert len(history) == 2
    latest = history[-1]
    assert latest.old_status == ApplicationStatus.APPLIED.value
    assert latest.new_status == ApplicationStatus.SCREENING.value


def test_active_to_terminal_transition_writes_history(db):
    app = _application(db)
    application_service.update_application(
        db, app.id, {"status": ApplicationStatus.SCREENING}
    )
    application_service.update_application(
        db, app.id, {"status": ApplicationStatus.OFFER}
    )
    application_service.update_application(
        db, app.id, {"status": ApplicationStatus.ACCEPTED}
    )
    history = _history_for(db, app.id)
    transitions = [(h.old_status, h.new_status) for h in history]
    assert transitions == [
        (None, "applied"),
        ("applied", "screening"),
        ("screening", "offer"),
        ("offer", "accepted"),
    ]


def test_terminal_status_cannot_be_changed(db):
    app = _application(db)
    application_service.update_application(
        db, app.id, {"status": ApplicationStatus.REJECTED}
    )
    with pytest.raises(InvalidStatusTransitionError):
        application_service.update_application(
            db, app.id, {"status": ApplicationStatus.APPLIED}
        )


def test_terminal_to_terminal_change_is_rejected(db):
    app = _application(db)
    application_service.update_application(
        db, app.id, {"status": ApplicationStatus.REJECTED}
    )
    with pytest.raises(InvalidStatusTransitionError):
        application_service.update_application(
            db, app.id, {"status": ApplicationStatus.WITHDRAWN}
        )


def test_no_op_status_on_terminal_does_not_raise(db):
    app = _application(db)
    application_service.update_application(
        db, app.id, {"status": ApplicationStatus.REJECTED}
    )
    result = application_service.update_application(
        db, app.id, {"status": ApplicationStatus.REJECTED}
    )
    assert result.status == ApplicationStatus.REJECTED.value
    history = _history_for(db, app.id)
    assert len(history) == 2


def test_update_unknown_application_raises(db):
    with pytest.raises(ApplicationNotFoundError):
        application_service.update_application(db, 99999, {"role_title": "x"})


# ---------- delete cascade ----------


def test_delete_application_cascades_status_history(db):
    app = _application(db)
    app_id = app.id
    application_service.update_application(
        db, app_id, {"status": ApplicationStatus.SCREENING}
    )
    application_service.delete_application(db, app_id)

    # Re-query history directly via the repo to confirm deletion at DB level
    from app.repositories import application as application_repo

    assert application_repo.list_status_history(db, app_id) == []


def test_delete_unknown_application_raises(db):
    with pytest.raises(ApplicationNotFoundError):
        application_service.delete_application(db, 99999)


# ---------- company delete conflict ----------


def test_delete_company_with_applications_raises_conflict(db):
    company = _company(db)
    _application(db, company=company)
    with pytest.raises(CompanyHasApplicationsError):
        company_service.delete_company(db, company.id)


def test_delete_company_with_no_applications_succeeds(db):
    company = _company(db)
    company_service.delete_company(db, company.id)


# ---------- route smoke tests ----------


def test_post_application_rejects_status_in_payload(client, db):
    company = _company(db)
    response = client.post(
        "/v1/applications",
        json={
            "company_id": company.id,
            "role_title": "Backend Engineer",
            "source": "referral",
            "applied_at": date.today().isoformat(),
            "status": "applied",
        },
    )
    assert response.status_code == 422
    body = response.json()
    assert body["error"] == "validation_error"
    assert any(err["field"] == "status" for err in body["errors"])


def test_post_application_rejects_future_applied_at(client, db):
    company = _company(db)
    future = (date.today() + timedelta(days=2)).isoformat()
    response = client.post(
        "/v1/applications",
        json={
            "company_id": company.id,
            "role_title": "Engineer",
            "source": "referral",
            "applied_at": future,
        },
    )
    assert response.status_code == 422
    assert any(
        err["field"] == "applied_at" for err in response.json()["errors"]
    )


def test_post_application_rejects_min_greater_than_max_salary(client, db):
    company = _company(db)
    response = client.post(
        "/v1/applications",
        json={
            "company_id": company.id,
            "role_title": "Engineer",
            "source": "referral",
            "applied_at": date.today().isoformat(),
            "salary_range": {"min": 200000, "max": 100000, "currency": "USD"},
        },
    )
    assert response.status_code == 422


def test_post_application_rejects_lowercase_currency(client, db):
    company = _company(db)
    response = client.post(
        "/v1/applications",
        json={
            "company_id": company.id,
            "role_title": "Engineer",
            "source": "referral",
            "applied_at": date.today().isoformat(),
            "salary_range": {"min": 100, "max": 200, "currency": "usd"},
        },
    )
    assert response.status_code == 422


def test_post_application_happy_path_returns_201_with_location(client, db):
    company = _company(db)
    response = client.post(
        "/v1/applications",
        json={
            "company_id": company.id,
            "role_title": "Backend Engineer, New Grad",
            "source": "referral",
            "posting_url": "https://example.com/jobs/123",
            "salary_range": {"min": 130000, "max": 160000, "currency": "USD"},
            "applied_at": date.today().isoformat(),
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "applied"
    assert response.headers["location"] == f"/v1/applications/{body['id']}"


def test_get_application_not_found_returns_404_envelope(client):
    response = client.get("/v1/applications/99999")
    assert response.status_code == 404
    assert response.json()["error"] == "application_not_found"


def test_patch_application_status_returns_updated_resource(client, db):
    company = _company(db)
    create = client.post(
        "/v1/applications",
        json={
            "company_id": company.id,
            "role_title": "Engineer",
            "source": "referral",
            "applied_at": date.today().isoformat(),
        },
    )
    app_id = create.json()["id"]
    response = client.patch(
        f"/v1/applications/{app_id}", json={"status": "screening"}
    )
    assert response.status_code == 200
    assert response.json()["status"] == "screening"


def test_status_history_endpoint_returns_trail(client, db):
    company = _company(db)
    create = client.post(
        "/v1/applications",
        json={
            "company_id": company.id,
            "role_title": "Engineer",
            "source": "referral",
            "applied_at": date.today().isoformat(),
        },
    )
    app_id = create.json()["id"]
    client.patch(f"/v1/applications/{app_id}", json={"status": "screening"})
    client.patch(f"/v1/applications/{app_id}", json={"status": "offer"})

    response = client.get(f"/v1/applications/{app_id}/status-history")
    assert response.status_code == 200
    body = response.json()
    transitions = [(h["old_status"], h["new_status"]) for h in body]
    assert transitions == [
        (None, "applied"),
        ("applied", "screening"),
        ("screening", "offer"),
    ]


def test_delete_company_with_applications_returns_409(client, db):
    company = _company(db)
    client.post(
        "/v1/applications",
        json={
            "company_id": company.id,
            "role_title": "Engineer",
            "source": "referral",
            "applied_at": date.today().isoformat(),
        },
    )
    response = client.delete(f"/v1/companies/{company.id}")
    assert response.status_code == 409
    body = response.json()
    assert body["error"] == "company_has_applications"
    assert body["status"] == 409
