# SDC Events API

[![CI](https://github.com/lllmoseslll/SDC_Event_API_mp-/actions/workflows/ci.yml/badge.svg)](https://github.com/lllmoseslll/SDC_Event_API_mp-/actions/workflows/ci.yml)

REST API for managing sports events and results. Built with FastAPI + PostgreSQL.

## Quick Start

```bash
# 1. Start the database
docker compose up -d

# 2. Set up Python environment
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt

# 3. Configure environment
cp .env.example .env

# 4. Run the server
  uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

API explorer available at: **http://localhost:8000/docs**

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

---

## Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | /events | Create an event |
| GET | /events | List events — filter by sport, status, date range |
| GET | /events/{id} | Get one event |
| PATCH | /events/{id}/status | Update status (enforces valid transitions) |
| POST | /events/{id}/result | Record result (completed events only) |
| GET | /health | Health check + DB connectivity |
