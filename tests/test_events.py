EVENT = {
    "name": "Arsenal vs Chelsea",
    "sport": "football",
    "start_time": "2025-08-10T15:00:00Z",
    "venue": "Emirates Stadium",
}


def create_event(client):
    return client.post("/api/v1/events/", json=EVENT).json()


# --- create ---

def test_create_event(client):
    r = client.post("/api/v1/events/", json=EVENT)
    assert r.status_code == 201
    assert r.json()["name"] == EVENT["name"]
    assert r.json()["status"] == "scheduled"


def test_create_event_rejects_naive_datetime(client):
    r = client.post("/api/v1/events/", json={**EVENT, "start_time": "2025-08-10T15:00:00"})
    assert r.status_code == 422


# --- list / get ---

def test_list_events(client):
    create_event(client)
    r = client.get("/api/v1/events/")
    assert r.status_code == 200
    assert len(r.json()) == 1


def test_get_event_not_found(client):
    r = client.get("/api/v1/events/nonexistent-id")
    assert r.status_code == 404


# --- state transitions ---

def test_valid_transition_scheduled_to_live(client):
    event_id = create_event(client)["id"]
    r = client.patch(f"/api/v1/events/{event_id}/status", json={"status": "live"})
    assert r.status_code == 200
    assert r.json()["status"] == "live"


def test_invalid_transition_scheduled_to_completed(client):
    event_id = create_event(client)["id"]
    r = client.patch(f"/api/v1/events/{event_id}/status", json={"status": "completed"})
    assert r.status_code == 400


def test_terminal_state_blocks_transition(client):
    event_id = create_event(client)["id"]
    client.patch(f"/api/v1/events/{event_id}/status", json={"status": "cancelled"})
    r = client.patch(f"/api/v1/events/{event_id}/status", json={"status": "live"})
    assert r.status_code == 400


# --- results ---

def test_record_result(client):
    event_id = create_event(client)["id"]
    client.patch(f"/api/v1/events/{event_id}/status", json={"status": "live"})
    client.patch(f"/api/v1/events/{event_id}/status", json={"status": "completed"})
    r = client.post(f"/api/v1/events/{event_id}/result", json={"home_score": 2, "away_score": 1, "winner": "home"})
    assert r.status_code == 201
    assert r.json()["winner"] == "home"


def test_duplicate_result_returns_409(client):
    event_id = create_event(client)["id"]
    client.patch(f"/api/v1/events/{event_id}/status", json={"status": "live"})
    client.patch(f"/api/v1/events/{event_id}/status", json={"status": "completed"})
    result = {"home_score": 2, "away_score": 1, "winner": "home"}
    client.post(f"/api/v1/events/{event_id}/result", json=result)
    r = client.post(f"/api/v1/events/{event_id}/result", json=result)
    assert r.status_code == 409


def test_result_requires_completed_status(client):
    event_id = create_event(client)["id"]
    r = client.post(f"/api/v1/events/{event_id}/result", json={"home_score": 1, "away_score": 0, "winner": "home"})
    assert r.status_code == 400


# --- timezone ---

def test_start_time_stored_as_utc(client):
    r = client.post("/api/v1/events/", json={**EVENT, "start_time": "2025-08-10T18:00:00+03:00"})
    assert r.status_code == 201
    assert r.json()["start_time"].startswith("2025-08-10T15:00:00")


# --- health ---

def test_health_check(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"
