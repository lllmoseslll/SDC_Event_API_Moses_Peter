# SDC Events API

[![CI](https://github.com/lllmoseslll/SDC_Event_API_Moses_Peter/actions/workflows/ci.yml/badge.svg)](https://github.com/lllmoseslll/SDC_Event_API_Moses_Peter/actions/workflows/ci.yml)

A REST API for managing sports events and their results, built with FastAPI and PostgreSQL. It enforces a one-way event lifecycle (`scheduled` to `live` to `completed`, or `cancelled`) and records one result per completed event.

Designed and built by [Moses Peter](https://mosespeter.com).

## Features

- Create events (name, sport, venue, start time) and list them, filtered by sport, status and date range.
- Status changes follow fixed rules; invalid moves return `400`.
- One result per event, only once the event is `completed`; a second result returns `409`.
- Timezone-safe: `start_time` must carry an explicit offset and is stored in UTC.
- Interactive API docs (Swagger UI) at `/docs`; health check that reports database connectivity.
- 12 pytest tests, run in GitHub Actions on every push and pull request.

## Tech stack

Python 3.11, FastAPI, SQLAlchemy, PostgreSQL (psycopg2), Uvicorn, pytest and httpx. Docker Compose runs the database.

## Run it locally

```bash
# 1. Start PostgreSQL (user, password and database are all set in docker-compose.yml)
docker compose up -d

# 2. Create a virtual environment and install dependencies
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

# 3. Point the app at the database
echo 'DATABASE_URL=postgresql://sdc:sdc@localhost:5432/sdc_events' > .env

# 4. Start the server
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

The API is at http://localhost:8000 and the interactive docs at **http://localhost:8000/docs**. Tables are created on startup.

`DATABASE_URL` is the only setting; it is read from the environment or a `.env` file.

## Tests

```bash
pip install -r requirements-dev.txt
DATABASE_URL=sqlite:///./test.db pytest tests/ -v      # PowerShell: $env:DATABASE_URL="sqlite:///./test.db"; pytest tests/ -v
```

The tests override the database with in-memory SQLite, so no PostgreSQL is needed. `DATABASE_URL` still has to be set because the app reads it on import. CI (`.github/workflows/ci.yml`) does the same on Python 3.11.

## Endpoints

All event routes are under `/api/v1`.

| Method | Path | Description |
|--------|------|-------------|
| POST | /api/v1/events | Create an event |
| GET | /api/v1/events | List events; filter by `sport`, `status`, `date_from`, `date_to` |
| GET | /api/v1/events/{id} | Get one event |
| PATCH | /api/v1/events/{id}/status | Update status (enforces valid transitions) |
| POST | /api/v1/events/{id}/result | Record result (completed events only) |
| GET | /health | Health check and DB connectivity |

## Project structure

```
main.py              FastAPI app, creates tables, mounts routers
app/
  database.py        engine, session, DATABASE_URL
  models/            Event and Result (SQLAlchemy)
  schemas/           request and response models (Pydantic)
  routes/            events.py, health.py
tests/               conftest.py (in-memory SQLite) and test_events.py
docker-compose.yml   PostgreSQL 15
.github/workflows/   CI: pytest on Python 3.11
```

---

## Design Decisions

### State transitions
The status lifecycle follows a one-way path: `scheduled → live → completed`, with `cancelled` reachable from either active state.

Valid moves:
- `scheduled` → `live` or `cancelled`
- `live` → `completed` or `cancelled`
- `completed` and `cancelled` are final states and can’t move anywhere else

**Decision:** I handled the rules directly inside the route handler using simple if-checks instead of building a separate mapping structure. Since the state machine is small and unlikely to grow much, this keeps things straightforward and easy to follow without extra abstraction.

For invalid transitions, I return a **400 Bad Request** with a message explaining the current state and what’s allowed. I considered using 422, but that didn’t feel right since the request itself is valid it’s just not allowed under the business rules.

---

### Duplicate results
Each event can only have one result. If someone tries to submit a second one, I return 409 Conflict.

**Decision:** I avoided silently overwriting existing results because that could hide mistakes or cause unexpected data issues. Returning 409 makes it clear something is already there and forces the client to handle it properly. If result edits are needed later, a dedicated `PATCH /events/{id}/result` endpoint with proper tracking would be a better approach.

Also, results can only be submitted when an event is in the `completed` state. Anything earlier returns a 400, to keep the workflow strict and predictable.

---

### Validation errors
FastAPI already handles request validation and returns a 422 Unprocessable Entity response automatically, with a structured format like:

```json
{
  "detail": [
    {
      "loc": ["body", "start_time"],
      "msg": "start_time must include timezone e.g. 2025-08-10T15:00:00Z",
      "type": "value_error"
    }
  ]
}
```

**Decision:** I kept FastAPI’s default validation behavior and didn’t add custom error handling here. It’s already consistent and easy for clients to parse. For business logic errors (like invalid state changes or duplicate results), I used 400 and 409 with simple messages. If a unified error format is needed later, that can be added with a global exception handler without changing core logic.

---

### Timezone handling
`start_time` is stored in UTC in the database. The API accepts any ISO 8601 datetime with an explicit timezone offset.

- `2025-08-10T15:00:00+03:00` — accepted, converted to UTC on write
- `2025-08-10T12:00:00Z` — accepted, already UTC
- `2025-08-10T15:00:00` — **rejected** with 422; no offset means the time is ambiguous

**Decision:** I don’t allow naive datetimes (without timezone). Instead of defaulting to UTC or relying on the server’s local time, I reject them at the schema level using a field_validator. This avoids the common bug where systems quietly assume the wrong timezone.

The idea is simple: if the timezone isn’t provided, the API won’t guess it the client has to be explicit since it’s the one that knows the correct context.

All responses return start_time in UTC. If a local time is needed for display, that’s handled on the client side.
