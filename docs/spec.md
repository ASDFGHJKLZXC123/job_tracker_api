# Job Application Tracker API

A self-hosted REST API to track job applications, companies, interview stages, and follow-up reminders, with contacts as an optional extension. Built as a portfolio project intended to be useful during an actual job search.

---

## Why this project

Job hunting generates a lot of state: which companies you've applied to, which role each application was for, what stage each one is in, who you've talked to, when to follow up, and what's coming up next. Most students start in a spreadsheet that slowly becomes unmanageable as contacts, interviews, and reminders pile up.

Turning that workflow into a real backend hits three goals at once:

1. **You actually need it.** Dogfooding forces you to make it good — if the reminder logic is annoying, you'll feel it.
2. **It's a portfolio piece you can talk about.** Interviewers like hearing about projects built to solve a real problem, especially when the problem is the interview process itself.
3. **It exercises core backend skills.** REST design, relational modeling, migrations, validation, testing, and, if deployed, basic authentication — the things most entry-level backend roles probe.

The goal is not a SaaS product. It's a clean, well-documented, testable API that a new grad can reasonably explain and defend in an interview.

---

## Project scope

The project is split into three levels, deliberately. Treating the whole feature list as one bag is how portfolio projects sprawl until they're never finished.

1. **Core Portfolio Version** — the first resume-ready version you finish; it may be local-only or deployed.
2. **Optional v1 Enhancements** — useful additions once core is stable.
3. **Future Improvements** — ambitious ideas you mention as future work but do not present as built unless they actually are.

Don't start v1 enhancements until core is stable and you've used it enough to validate the workflow. Don't touch future improvements until v1 is solid. Keeping these boundaries is the best way to finish the project without inflating it.

---

## Core Portfolio Version

This is the target version for a resume-ready project. If time is limited, prioritize applications, companies, status history, tests, migrations, and README before reminders or auth. It should include:

- CRUD for job applications (company, role, status, source, posting URL, salary range, applied date)
- CRUD for companies (name, website, careers page, notes)
- CRUD for events attached to applications (phone screens, take-homes, onsite rounds)
- Application status with explicit transition tracking (a separate `status_history` table)
- Simple manual follow-up reminders stored in the database (`create`, `list actionable`, `mark complete`); no background worker or automatic reminder creation in core
- Conditional authentication if the API is deployed or otherwise exposed beyond your machine — see the auth note below
- PostgreSQL with SQLAlchemy 2.0 and Alembic migrations
- Pydantic schemas for request and response validation
- pytest tests covering services and a small set of route smoke tests
- A clean README, an `.env.example`, and Docker Compose so a fresh clone runs locally
- A polished local Docker setup

**On auth:** this is a single-user API. There is no `users` table and no registration flow in the core version. If the API is internet-exposed, add auth. A static API key in `X-API-Key` is the simplest defensible choice. A single-user JWT login is also acceptable if the one allowed username/password or user record is configured through environment variables or a seed script. If the project stays local-only, auth is optional; don't add it just for optics.

---

## Optional v1 Enhancements

Add these only after core is stable and the base workflow feels solid.

- CRUD for contacts attached to companies (recruiters, hiring managers, referrals)
- Cursor pagination if offset pagination becomes a real limitation
- Filtering on applications by status, company, source, and date
- APScheduler worker that polls due reminders every minute and logs them
- RFC 7807 problem-detail error responses
- OpenAPI documentation cleanup with examples on every endpoint
- GitHub Actions running the test suite on every PR
- Real deployment to Fly.io, Railway, or a similar simple platform

---

## Future Improvements

These are intentionally outside the main build. Mention them as future work; never present them as built unless they actually are.

- Email forwarding endpoint that parses confirmation emails into applications automatically
- Weekly summary digest sent to your inbox
- Browser extension that captures the current job posting URL with one click
- Analytics: funnel conversion rates, median days-in-stage
- Celery + Redis for distributed background jobs (overkill for one user)
- Multi-user SaaS version with billing
- Resume / job-description matching

Including any of these in the core scope makes the project look more like a startup product than a focused new-grad portfolio API. Keeping them out of core makes the project feel focused and credible.

---

## Recommended tech stack

### Primary: Python + FastAPI + PostgreSQL

The pick if you're comfortable in Python:

- **FastAPI** — auto-generates OpenAPI docs at `/docs`, which is on-theme for an API project and good to show interviewers
- **Pydantic v2** for request and response schemas (FastAPI uses it natively)
- **SQLAlchemy 2.0** with the new typed ORM syntax
- **Alembic** for migrations
- **PostgreSQL** for the database — pick this over SQLite from day one so you learn real migrations
- **pytest** + **httpx** for tests
- **Uvicorn** as the ASGI server
- **Docker Compose** for local Postgres
- **APScheduler** for the optional reminder worker

### Alternative: Node.js + TypeScript

Equally valid, more common in some markets:

- **Fastify** or **Express** with **Zod** for validation
- **Prisma** as the ORM (excellent DX, generates types)
- **PostgreSQL**
- **BullMQ** + Redis for background jobs (when you get there)
- **Vitest** for tests

Pick the stack that matches the jobs you're applying to. If half your target roles are Python and half are Node, pick the one you know better — finishing matters more than the language. The rest of this doc uses the FastAPI stack for examples; translate as needed.

---

## Data model

Five core tables. Optional contacts add a sixth table later. Resist adding more until you need them.

| Table | Key fields | Purpose |
|---|---|---|
| `companies` | id, name, website, careers_url, notes, created_at, updated_at | One row per company you've applied to |
| `applications` | id, company_id (FK), role_title, status, source, posting_url, salary_range (JSONB), applied_at, created_at, updated_at | The core entity |
| `events` | id, application_id (FK), kind, scheduled_at, completed_at, notes, created_at, updated_at | Interviews, take-homes, recruiter calls |
| `reminders` | id, application_id (FK), due_at, message, completed_at, created_at, updated_at | Follow-up and prep reminders |
| `status_history` | id, application_id (FK), old_status, new_status, changed_at | Append-only log of status transitions |

Optional v1 table:

| Table | Key fields | Purpose |
|---|---|---|
| `contacts` | id, company_id (FK), name, role, email, linkedin_url, notes, created_at, updated_at | Recruiters, hiring managers, referrals |

The `status_history` table is the design choice to highlight in interviews. Storing only the current status loses the trail. A separate immutable history table demonstrates you're thinking about audit logs, time-in-stage analytics, and the difference between current state and event history. It's a small amount of extra code with disproportionate signal value.

On application creation, insert an initial status-history row with `old_status = null` and `new_status = applied`. After that, insert a new history row only when the incoming status differs from the current status. Updating notes, URLs, salary, or other non-status fields must not write status history.

`salary_range` as JSONB is a speed-of-building choice, not permission for arbitrary JSON. Validate it with Pydantic as `{ "min"?: int, "max"?: int, "currency": str }`. Allow partial ranges with only `min` or only `max`, require `min <= max` when both are present, and validate `currency` as a three-letter ISO 4217-style uppercase code such as `USD`. If salary filtering or sorting becomes important, split it into `salary_min`, `salary_max`, and `salary_currency` columns.

Use small enums for fields that drive filtering. `applications.source` should be one of `company_site`, `linkedin`, `referral`, `recruiter`, or `other`. `events.kind` should be one of `recruiter_call`, `phone_screen`, `technical`, `onsite`, `take_home`, `offer_call`, or `other`. Keep free-form context in `notes`.

Use date fields where the real-world value is a date and timestamp fields where time matters. `applied_at` is a date and must not be in the future. `scheduled_at`, `due_at`, `completed_at`, `created_at`, `updated_at`, and `changed_at` are timezone-aware timestamps stored in UTC. All mutable tables should have `created_at` and `updated_at`; `status_history` is append-only and only needs `changed_at`.

At minimum, index foreign keys, `status_history (application_id, changed_at)`, and `reminders (due_at)`. All fields are optional unless explicitly marked required here or implied by primary/foreign keys. Keep `companies.name`, `applications.company_id`, `applications.role_title`, `applications.status`, `applications.source`, `applications.applied_at`, `events.kind`, `events.scheduled_at`, `reminders.due_at`, and `reminders.message` non-null.

Use restrictive deletes by default. Deleting a company with applications should return a conflict until its applications are deleted explicitly. Deleting an application should cascade to its events, reminders, and status history, because those rows have no useful meaning without the application. Deleting an event or reminder deletes only that row. Do not soft-delete in the core version.

### Status enum

```
applied → screening → technical → onsite → offer → accepted
                                                 ↘ rejected
                                                 ↘ withdrawn
                                                 ↘ ghosted
```

`ghosted` is a real state — track it, it's data about which companies waste candidates' time. Treat it as a terminal manual status you set after a reasonable follow-up window, not as an automatic system inference.

Keep the enum small. If you need more granularity, add an event or a note rather than a new status.

Use deliberately simple transition rules:

- New applications always start as `applied`.
- Active statuses are `applied`, `screening`, `technical`, `onsite`, and `offer`.
- Terminal statuses are `accepted`, `rejected`, `withdrawn`, and `ghosted`.
- From any active status, allow moving to any other active status. This permits real job-search messiness like `technical` back to `screening` after a reschedule.
- From any active status, allow moving to any terminal status.
- Terminal statuses are final in the core version. Reject all status changes from a terminal status, including terminal-to-terminal changes like `rejected` to `withdrawn`; only no-op patches are allowed. If you need to reverse one, create a new application or explicitly add a future "reopen" feature.
- No-op status updates, such as sending `status: "applied"` to an already-applied application, are valid and return `200` with the unchanged resource. They do not create history rows and do not bump `updated_at` unless another field actually changed.

This means `applied` can technically jump straight to `offer`, but the better workflow is to capture missing detail as events. The API should allow the jump because over-policing candidate workflows creates more friction than value.

### Relationships

A company has many applications (you might apply to multiple roles at the same company over time). An application belongs to one company and has many events, many reminders, and many status-history records. In optional v1, a company can also have many contacts. Contacts attach to companies by default, because the same recruiter often works multiple roles; if a contact matters mainly to one application, capture that context in notes or events rather than adding a join table.

---

## API design

RESTful JSON, plural nouns, versioned under `/v1`.

### Companies

```
GET    /v1/companies?limit=50&offset=0
POST   /v1/companies
GET    /v1/companies/{company_id}
PATCH  /v1/companies/{company_id}
DELETE /v1/companies/{company_id}
```

### Applications

```
GET    /v1/applications?limit=50&offset=0
POST   /v1/applications
GET    /v1/applications/{application_id}
PATCH  /v1/applications/{application_id}
DELETE /v1/applications/{application_id}
GET    /v1/applications/{application_id}/status-history
```

Create applications without a `status` field. New applications always start as `applied`; reject `status` in the create payload rather than silently ignoring it.

List endpoints should support basic offset pagination in core. Use `limit` and `offset`, default `limit` to `50`, and reject `limit > 100` with `422` rather than silently clamping. Return a bare JSON array, not an envelope, so core list endpoints stay simple and avoid a `COUNT(*)` query. If a client later needs totals, add an optional response envelope in v1.

Use resource-specific default ordering:

- Companies: `created_at DESC`
- Applications: `applied_at DESC, created_at DESC`
- Application status history: `changed_at ASC`
- Events under an application: `scheduled_at ASC`
- Reminders, including nested application reminders: `due_at ASC`
- Actionable reminders: `due_at ASC`

### Contacts (Optional v1)

```
GET    /v1/companies/{company_id}/contacts
POST   /v1/companies/{company_id}/contacts
GET    /v1/contacts/{contact_id}
PATCH  /v1/contacts/{contact_id}
DELETE /v1/contacts/{contact_id}
```

### Events

```
GET    /v1/applications/{application_id}/events
POST   /v1/applications/{application_id}/events
GET    /v1/events/{event_id}
PATCH  /v1/events/{event_id}
DELETE /v1/events/{event_id}
```

Create events under an application; do not include `application_id` in the request body because it comes from the path. Event completion uses client-supplied `completed_at` because you may record an interview after it happened. `PATCH /v1/events/{event_id}` may set `completed_at` to a timezone-aware timestamp or clear it with `completed_at: null` if it was recorded by mistake. Reject `completed_at` values before `scheduled_at` or in the future.

### Reminders

```
GET    /v1/reminders
GET    /v1/applications/{application_id}/reminders
POST   /v1/applications/{application_id}/reminders
PATCH  /v1/reminders/{reminder_id}
DELETE /v1/reminders/{reminder_id}
```

Create reminders under an application; do not include `application_id` in the request body because it comes from the path. `GET /v1/reminders` lists reminders globally, while `GET /v1/applications/{application_id}/reminders` lists reminders for one application.

`GET /v1/reminders?due=actionable` returns incomplete reminders with `due_at <= now()`, ordered by `due_at` ascending. Use `actionable`, not `upcoming`, because these reminders are due now or overdue rather than future-dated. Future scheduled reminders are returned by the default list endpoint. `PATCH /v1/reminders/{reminder_id}` can edit `message` or `due_at`. Mark a reminder complete with `{ "completed": true }`; the server stamps `completed_at = now()` in UTC. If the reminder is already complete, this is a no-op and preserves the original `completed_at`. Un-complete an accidentally completed reminder with `{ "completed": false }`, which clears `completed_at`; if the reminder is already incomplete, this is a no-op. Do not accept client-supplied `completed_at` in reminder requests.

---

## API conventions

Use `PATCH` for partial updates, never `PUT`. Status changes are partial updates and should go through `PATCH /v1/applications/{application_id}`. A no-op patch is valid and returns `200` with the unchanged resource; only actual changes bump `updated_at`. Return `201 Created` with the new resource in the body and a `Location` header on creation. Use ISO 8601 for timestamps; require timezone-aware datetimes for timestamp fields, store UTC, and use plain dates for date-only fields like `applied_at`. Configure Pydantic schemas with `extra = "forbid"` so unknown request fields fail fast instead of being silently ignored. Keep route handlers thin — validate, call a service, return a schema.

For errors in the core version, a simple consistent format is enough:

```json
{
  "error": "application_not_found",
  "message": "No application exists with the given id.",
  "status": 404
}
```

Validation errors use the same envelope plus field details:

```json
{
  "error": "validation_error",
  "message": "Request validation failed.",
  "status": 422,
  "errors": [
    { "field": "salary_range.min", "message": "Must be less than or equal to salary_range.max." }
  ]
}
```

Conflict errors also use the same envelope. For example, deleting a company with applications should return:

```json
{
  "error": "company_has_applications",
  "message": "Delete the company's applications before deleting the company.",
  "status": 409
}
```

Upgrade to RFC 7807 problem details in v1. The structure is similar but standardized — worth knowing about because some interviewers will ask.

---

## Example: create an application

Request:

```http
POST /v1/applications
Content-Type: application/json

{
  "company_id": 12,
  "role_title": "Backend Engineer, New Grad",
  "source": "referral",
  "posting_url": "https://example.com/jobs/123",
  "salary_range": { "min": 130000, "max": 160000, "currency": "USD" },
  "applied_at": "2026-04-20"
}
```

Response:

```http
201 Created
Location: /v1/applications/47

{
  "id": 47,
  "company_id": 12,
  "role_title": "Backend Engineer, New Grad",
  "status": "applied",
  "source": "referral",
  "posting_url": "https://example.com/jobs/123",
  "salary_range": { "min": 130000, "max": 160000, "currency": "USD" },
  "applied_at": "2026-04-20",
  "updated_at": "2026-04-26T14:32:11Z"
}
```

---

## Architecture

Three layers, kept thin:

```
HTTP route  →  service  →  repository  →  Postgres
              (business    (SQLAlchemy
               logic)       queries)
```

Routes parse and validate input via Pydantic, call services, and serialize responses — no business logic, no SQL. Services own business rules: creating an application with initial status history, updating status with transition validation, marking reminders complete, and enforcing delete behavior. Creating an application does **not** automatically create a default 7-day follow-up reminder in the core version; clients create reminders explicitly. When `status` changes, the service validates the transition and, in one transaction, updates `applications.status` and inserts a `status_history` row. Repositories are thin query modules around SQLAlchemy; avoid generic interfaces unless the project needs them. Routes never touch the ORM directly.

The optional reminder worker runs alongside the API:

```
┌─────────────┐         ┌──────────────┐
│  FastAPI    │         │   Worker     │
│  (uvicorn)  │         │ (APScheduler)│
└──────┬──────┘         └──────┬───────┘
       │                       │
       └───────┬───────────────┘
               ▼
         ┌──────────┐
         │ Postgres │
         └──────────┘
```

For the optional v1 build, the worker can run inside the API process via APScheduler's background scheduler. That's acceptable for a local or single-instance deployment, but if you ever run multiple replicas, keep the worker separate or disable the in-process scheduler.

---

## Reminder design

For the core version, reminders don't need a worker at all. Store them in the database, expose a "list actionable" endpoint for incomplete reminders with `due_at <= now()`, and allow marking complete by server-stamping `completed_at`. That's enough.

In v1, add APScheduler running on a one-minute interval that scans for `due_at <= now() AND completed_at IS NULL`, logs them to stdout, and (optionally) sends email via Resend or Postmark. The polling query needs an index on `(completed_at, due_at)` once it grows — that's another good interview talking point.

---

## Project layout

```
job-tracker-api/
├── app/
│   ├── __init__.py
│   ├── main.py                    # FastAPI app factory
│   ├── config.py                  # Pydantic Settings
│   ├── db.py                      # engine, session
│   ├── auth.py                    # conditional API key or single-user JWT verification
│   ├── models/
│   │   ├── company.py
│   │   ├── application.py
│   │   ├── contact.py             # optional v1
│   │   ├── event.py
│   │   ├── reminder.py
│   │   └── status_history.py
│   ├── schemas/                   # Pydantic request/response schemas
│   ├── repositories/              # SQL queries
│   ├── services/                  # business logic
│   └── routes/                    # HTTP endpoints
├── alembic/
├── tests/
│   ├── conftest.py
│   ├── test_applications.py
│   ├── test_companies.py
│   └── test_reminders.py
├── pyproject.toml
├── Dockerfile
├── docker-compose.yml
├── README.md
└── .env.example
```

Resist nesting deeper than this. New-grad projects often die under premature abstraction.

---

## Setup

```bash
git clone <your-repo> && cd job-tracker-api
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env

docker compose up -d                 # starts postgres
alembic upgrade head                 # runs migrations
uvicorn app.main:app --reload        # starts the API
```

For the core version, Docker Compose only needs to run Postgres; the API runs on your host via Uvicorn. Your `.env` should at least define `DATABASE_URL`. If tests use a separate database, document `TEST_DATABASE_URL`. Add auth-related settings only if auth is enabled.

Use Alembic autogenerate to draft migrations, then review and edit the generated migration before committing it. Don't treat autogenerated migrations as automatically correct.

Open `http://localhost:8000/docs` for the auto-generated Swagger UI during local development. If auth is enabled on a deployed instance, put `/docs` behind the same auth check or disable it; don't leave public docs enabled by accident.

---

## Build order

Each stage has explicit completion criteria. Move to the next stage only when the current one passes.

### Stage 1 — Project setup

- FastAPI app runs locally
- `/health` endpoint returns success
- PostgreSQL runs via Docker Compose
- SQLAlchemy connects to the database
- Alembic is configured and `alembic upgrade head` runs cleanly
- pytest runs (even with zero tests)

### Stage 2 — Companies

- Company model exists with migrations
- Create, list with pagination, get, update, and delete work for companies
- Service tests cover create, update, delete, and list pagination
- Route tests cover one happy path, one validation failure, and one not-found case

### Stage 3 — Applications

- Application model exists with migrations
- Create, list with pagination, get, update, and delete work for applications
- Application status enum is validated on patch input
- Create requests reject a `status` field; new applications always start as `applied`
- Create requests reject future `applied_at` dates
- Creating an application inserts the initial `status_history` row with `old_status = null` and `new_status = applied`
- Deleting a company with applications returns a conflict instead of cascading
- Deleting an application cascades to its events, reminders, and status history
- Service tests cover create, list pagination, update, company delete conflict behavior, application delete cascade behavior, one validation failure, and one not-found case
- Route tests cover one happy path, one validation failure, and one not-found case

### Stage 4 — Status history

- Updating status writes a row to `status_history`
- `GET /v1/applications/{application_id}/status-history` returns the trail
- Service tests verify a status change creates exactly one new history row
- Service tests verify that updating a non-status field or sending the same status does *not* write history
- Service tests verify no-op status patches return `200` and do not bump `updated_at`
- Service tests verify terminal statuses cannot be reopened in core

### Stage 5 — Events

- Events can be added under an application
- Event endpoints support create, list by application, get, patch, and delete
- `events.kind` is validated against the documented enum
- Create requests do not include `application_id` in the body
- Event completion accepts client-supplied `completed_at`; clearing `completed_at` un-completes the event
- Event completion rejects `completed_at` before `scheduled_at` or in the future
- Tests cover happy paths and at least one validation or not-found case

### Stage 6 — Reminders

- Reminders can be created, listed globally with pagination, listed by application, listed with `due=actionable`, edited, marked complete, and un-completed
- Create requests do not include `application_id` in the body
- `due=actionable` returns incomplete reminders with `due_at <= now()`
- Editing allows `message` and `due_at` changes
- Completion accepts `{ "completed": true }`, server-stamps `completed_at`, and excludes completed reminders from `due=actionable`
- Un-completion accepts `{ "completed": false }` and clears `completed_at`
- Repeating completion or un-completion is idempotent and does not rewrite timestamps unnecessarily
- Creating an application does not automatically create a reminder
- Tests verify reminder creation, per-application listing, actionable filtering, message/due-date editing, completion, un-completion, and the no-auto-reminder behavior

### Stage 7 — Auth

- If the project stays local-only, this stage is optional
- Authentication is wired up if the API is deployed or otherwise exposed (`X-API-Key` or single-user JWT)
- Protected API endpoints reject unauthenticated requests with `401`; `/health` remains public
- `/docs` stays public for local development, but deployed docs are either protected or disabled
- Route tests include at least one authenticated success case and one `401`

### Stage 8 — Polish

- README includes quick start commands, env vars, migrations, tests, and auth usage if enabled
- `.env.example` is included; no real secrets in the repo
- Service tests exist for create application, initial status history, update status with history write, create reminder, mark reminder complete, and one invalid transition or input path
- Route tests cover a validation error with the `errors` array and a conflict error for deleting a company with applications
- From a clean clone, `docker compose up -d`, `alembic upgrade head`, and `pytest` all succeed using only documented setup steps
- If the project is deployed, the README says where; if not, it clearly states the project is local-only

---

## Testing strategy

Three layers, in this priority order.

**Service tests** are the most valuable. Test creating an application, the initial status-history row, updating status, the resulting status-history row, no-op status updates, terminal-status rejection, creating reminders, marking them complete, and handling invalid inputs. Use a real database session wrapped in a transaction that rolls back per test — faster than recreating the schema, and closer to what you'll see in production codebases.

**Repository tests** only for non-trivial queries. If a repository method is just straightforward CRUD, cover it through service tests with a real database session instead of building a second overlapping suite.

**Route tests** via FastAPI's `TestClient`. A handful of happy paths plus one validation error and one not-found per resource is enough. After auth is added, keep route tests as smoke tests for protection, validation, and one happy path per resource rather than duplicating full service coverage.

Skip: unit tests on Pydantic schemas (the library is already tested) and tests that mock the ORM (worse than no test).

---

## Deployment

Deployment is optional but adds resume value. Keep the local setup strong first.

For an **API-only deploy**, use one simple platform such as Fly.io or Railway and ship the API with Postgres.

For an **API + reminder worker deploy**, keep the worker separate or stay on a single instance if you're using an in-process scheduler.

Keep secrets in environment variables loaded via Pydantic `Settings`. Never commit `.env`. Provide `.env.example` with dummy values so a fresh clone (yours, six months from now, or an interviewer's) can boot.

For the core version, a strong local Docker setup with a clear README is fully acceptable in place of a real deployment. State that explicitly in the README rather than leaving it ambiguous.

---

## What to talk about in interviews

Lead with design choices, not the feature list. Interviewers can read a feature list. They want to hear you reason about trade-offs.

Good talking points:

- Why a separate `status_history` table instead of just updating the current status
- Why companies and applications are separate tables (and what breaks if they're merged)
- Why contacts are optional v1 and attach to companies, not applications
- Why `PATCH` and not `PUT` for status changes
- Why offset pagination is fine initially, and when you'd switch to cursors
- How the reminder design would change if usage grew beyond a single-user or single-instance setup
- Why the worker is (or isn't) a separate process, and what you'd change at scale
- What you'd do differently if you started over

Interviewers often ask what you would change on a second pass. Have one specific answer ready. Concrete examples:

- "I stored `salary_range` as a JSON column for speed of building. If I needed to filter or sort by salary, I'd split it into `salary_min`, `salary_max`, and `currency` columns and add an index."
- "I kept core reminders manual because a database row plus an actionable-reminders query solves the workflow without adding a worker. If I needed automated notifications later, I'd add a small polling worker first and only move to a job queue once reliability needs justified it."
- "I let the worker run inside the API process via APScheduler. That's fine for a hobby deploy, but it means scaling the API horizontally would run the polling job multiple times. I'd extract it into a separate process and use a Postgres advisory lock or `SKIP LOCKED` to keep work from doubling up."
- "I skipped a frontend because the API was the project. Before I'd show this to a designer or a frontend role, I'd build a small SvelteKit or React UI on top — partly because dogfooding the API through Swagger UI gets old fast."

The pattern in all four is the same: name the choice, explain why it was right *for this scope*, then describe the upgrade path. That's what interviewers are listening for.

A short example of how to frame the project verbally:

> I built a job application tracker API to solve a real workflow problem during my own job hunt. It's FastAPI, Postgres, SQLAlchemy, and Alembic. The architecture is split into routes, services, and repositories so the route layer stays thin and the business rules are easy to test. One design choice I'm happy with is storing status changes in a separate `status_history` table — I can show how each application moved through the funnel instead of only its current state, which would have been a lot harder to add later.

---

## Resume bullet examples

Adapt these to match your actual scope:

- Built a FastAPI and PostgreSQL API for tracking job applications, interview events, status changes, and follow-up reminders.
- Designed relational data models with SQLAlchemy 2.0 and Alembic migrations, including a status-history table to track how applications moved through each stage over time.
- Implemented RESTful endpoints with Pydantic validation, separating HTTP handlers, business logic, and database queries into clear modules tested with pytest.
- Documented local development with Docker Compose, environment-based configuration, and a project README covering setup, tests, and design trade-offs.

Only mention deployment, authenticated access, or optional features in resume bullets if you actually built them.

---

## License

MIT — pick something permissive so you can show the code without thinking about it.
