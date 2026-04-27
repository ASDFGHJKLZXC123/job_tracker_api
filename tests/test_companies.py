import pytest

from app.services import company as company_service
from app.services.exceptions import CompanyNotFoundError


# ---------- service-layer tests ----------


def _make_company(db, **overrides):
    fields = dict(
        name="Acme Corp",
        website="https://acme.example.com",
        careers_url="https://acme.example.com/careers",
        notes=None,
    )
    fields.update(overrides)
    return company_service.create_company(db, **fields)


def test_create_company_persists_fields_and_timestamps(db):
    company = _make_company(db, name="Globex", notes="Phone screen scheduled")

    assert company.id is not None
    assert company.name == "Globex"
    assert company.notes == "Phone screen scheduled"
    assert company.created_at is not None
    assert company.updated_at is not None


def test_get_company_returns_company(db):
    created = _make_company(db)
    fetched = company_service.get_company(db, created.id)
    assert fetched.id == created.id


def test_get_company_raises_when_missing(db):
    with pytest.raises(CompanyNotFoundError):
        company_service.get_company(db, 99999)


def test_list_companies_orders_by_created_at_desc(db):
    a = _make_company(db, name="A")
    b = _make_company(db, name="B")
    c = _make_company(db, name="C")

    rows = company_service.list_companies(db, limit=50, offset=0)
    ids = [r.id for r in rows]
    # Most recently created first: c, b, a
    assert ids[:3] == [c.id, b.id, a.id]


def test_list_companies_respects_limit_and_offset(db):
    created = [_make_company(db, name=f"Co {i}") for i in range(5)]
    created_desc = list(reversed(created))

    page1 = company_service.list_companies(db, limit=2, offset=0)
    page2 = company_service.list_companies(db, limit=2, offset=2)

    assert [c.id for c in page1] == [created_desc[0].id, created_desc[1].id]
    assert [c.id for c in page2] == [created_desc[2].id, created_desc[3].id]


def test_update_company_changes_fields(db):
    company = _make_company(db, name="Initech", website=None)
    updated = company_service.update_company(
        db, company.id, {"website": "https://initech.example.com"}
    )
    assert updated.website == "https://initech.example.com"
    assert updated.name == "Initech"


def test_update_company_with_no_fields_returns_unchanged(db):
    company = _make_company(db, name="Initech")
    before_updated_at = company.updated_at
    result = company_service.update_company(db, company.id, {})
    assert result.id == company.id
    assert result.updated_at == before_updated_at


def test_update_company_raises_when_missing(db):
    with pytest.raises(CompanyNotFoundError):
        company_service.update_company(db, 99999, {"name": "Nope"})


def test_delete_company_removes_record(db):
    company = _make_company(db)
    company_service.delete_company(db, company.id)
    with pytest.raises(CompanyNotFoundError):
        company_service.get_company(db, company.id)


def test_delete_company_raises_when_missing(db):
    with pytest.raises(CompanyNotFoundError):
        company_service.delete_company(db, 99999)


# ---------- route smoke tests ----------


def test_post_company_returns_201_with_location_header(client):
    response = client.post(
        "/v1/companies",
        json={"name": "Hooli", "website": "https://hooli.example.com"},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "Hooli"
    assert body["website"] == "https://hooli.example.com"
    assert response.headers["location"] == f"/v1/companies/{body['id']}"


def test_post_company_with_unknown_field_returns_422(client):
    response = client.post(
        "/v1/companies",
        json={"name": "Hooli", "secret_field": "rejected"},
    )
    assert response.status_code == 422
    body = response.json()
    assert body["error"] == "validation_error"
    assert body["status"] == 422
    assert isinstance(body["errors"], list) and body["errors"]


def test_post_company_missing_required_name_returns_422(client):
    response = client.post("/v1/companies", json={"website": "https://x.example.com"})
    assert response.status_code == 422
    body = response.json()
    assert body["error"] == "validation_error"
    assert any(err["field"] == "name" for err in body["errors"])


def test_get_company_not_found_returns_404_envelope(client):
    response = client.get("/v1/companies/99999")
    assert response.status_code == 404
    assert response.json() == {
        "error": "company_not_found",
        "message": "No company exists with the given id.",
        "status": 404,
    }


def test_list_companies_rejects_limit_above_max(client):
    response = client.get("/v1/companies?limit=101")
    assert response.status_code == 422


def test_patch_company_updates_fields(client):
    create = client.post("/v1/companies", json={"name": "Vandelay"})
    company_id = create.json()["id"]

    response = client.patch(
        f"/v1/companies/{company_id}", json={"notes": "Pivoted to importing"}
    )
    assert response.status_code == 200
    assert response.json()["notes"] == "Pivoted to importing"


def test_delete_company_returns_204(client):
    create = client.post("/v1/companies", json={"name": "DeleteMe Inc"})
    company_id = create.json()["id"]
    response = client.delete(f"/v1/companies/{company_id}")
    assert response.status_code == 204
    follow = client.get(f"/v1/companies/{company_id}")
    assert follow.status_code == 404
