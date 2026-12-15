"""Comprehensive automated test suite for the Event RSVP application.

Covers CRUD, strict input validation, email privacy masking, capacity enforcement,
concurrent RSVP race conditions, and frontend static serving.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import main


@pytest.fixture()
def isolated_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Configure an isolated, unseeded SQLite database per test."""
    db_file = tmp_path / "test_events.db"
    monkeypatch.setattr(main, "DB_PATH", db_file)
    monkeypatch.setenv("EVENT_RSVP_SEED_DEMO", "false")
    main._INITIALIZED_DBS.discard(db_file.resolve())
    main.init_db(db_file)
    return db_file


@pytest.fixture()
def client(isolated_db: Path) -> TestClient:
    with TestClient(main.app) as test_client:
        yield test_client


def _create_sample_event(
    client: TestClient,
    *,
    title: str = "AI Engineering Meetup",
    capacity: int = 2,
    date_time: str = "2026-12-20T18:30",
) -> dict:
    resp = client.post(
        "/api/events",
        json={
            "title": title,
            "description": "Hands-on meetup on software factories.",
            "date_time": date_time,
            "location": "Innovation Hall",
            "capacity": capacity,
        },
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def test_health_and_static_routes(client: TestClient) -> None:
    assert client.get("/api/health").json() == {"status": "ok"}

    index_res = client.get("/")
    assert index_res.status_code == 200
    assert "Gatherly - Event RSVP" in index_res.text
    assert "—" not in index_res.text

    assert client.get("/static/styles.css").status_code == 200
    js_res = client.get("/static/app.js")
    assert js_res.status_code == 200
    assert "refreshEventDetail" in js_res.text
    assert "openDeleteRsvpModal" in js_res.text


def test_demo_seeding_controlled_by_env(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    db_file = tmp_path / "seeded.db"
    monkeypatch.setattr(main, "DB_PATH", db_file)
    monkeypatch.setenv("EVENT_RSVP_SEED_DEMO", "true")
    main._INITIALIZED_DBS.discard(db_file.resolve())

    with TestClient(main.app) as seeded_client:
        events = seeded_client.get("/api/events").json()
        assert len(events) == 3
        # Calling init_db again is idempotent
        main.init_db(db_file)
        assert len(seeded_client.get("/api/events").json()) == 3


def test_event_crud_lifecycle(client: TestClient) -> None:
    # Create
    ev = _create_sample_event(client, title="Launch Night", capacity=10)
    ev_id = ev["id"]
    assert ev["yes_count"] == 0
    assert ev["no_count"] == 0
    assert ev["spots_remaining"] == 10
    assert ev["is_full"] is False

    # List
    listed = client.get("/api/events").json()
    assert len(listed) == 1
    assert listed[0]["title"] == "Launch Night"

    # Detail
    detail = client.get(f"/api/events/{ev_id}").json()
    assert detail["title"] == "Launch Night"
    assert detail["rsvps"] == []

    # Update
    updated = client.put(
        f"/api/events/{ev_id}",
        json={
            "title": "Launch Night v2",
            "description": "Updated agenda.",
            "date_time": "2026-12-21T19:00",
            "location": "Main Auditorium",
            "capacity": 25,
        },
    )
    assert updated.status_code == 200
    assert updated.json()["title"] == "Launch Night v2"
    assert updated.json()["capacity"] == 25

    # Delete
    deleted = client.delete(f"/api/events/{ev_id}")
    assert deleted.status_code == 200
    assert client.get(f"/api/events/{ev_id}").status_code == 404


def test_event_not_found_endpoints(client: TestClient) -> None:
    assert client.get("/api/events/9999").status_code == 404
    assert client.delete("/api/events/9999").status_code == 404
    res = client.put(
        "/api/events/9999",
        json={
            "title": "Ghost",
            "description": "Missing",
            "date_time": "2026-12-20T10:00",
            "location": "Nowhere",
            "capacity": 5,
        },
    )
    assert res.status_code == 404


def test_reject_boolean_capacity(client: TestClient) -> None:
    """Regression test: JSON booleans must not coerce into integer capacity."""
    for bad_cap in [True, False]:
        resp = client.post(
            "/api/events",
            json={
                "title": "Bad Capacity",
                "description": "Desc",
                "date_time": "2026-12-20T18:00",
                "location": "Room A",
                "capacity": bad_cap,
            },
        )
        assert resp.status_code == 422
        assert "capacity" in resp.json()["errors"]


def test_reject_invalid_capacity_and_blank_fields(client: TestClient) -> None:
    resp = client.post(
        "/api/events",
        json={
            "title": "   ",
            "description": "",
            "date_time": "2026-12-20T18:00",
            "location": "   ",
            "capacity": 0,
        },
    )
    assert resp.status_code == 422
    errors = resp.json()["errors"]
    assert "title" in errors
    assert "description" in errors
    assert "location" in errors
    assert "capacity" in errors


def test_strict_datetime_validation(client: TestClient) -> None:
    """Regression test: date-only and compact strings must be rejected."""
    for bad_dt in ["20261220", "2026-12-20", "not-a-date", "2026-02-30T10:00"]:
        resp = client.post(
            "/api/events",
            json={
                "title": "Date Check",
                "description": "Desc",
                "date_time": bad_dt,
                "location": "Hall",
                "capacity": 5,
            },
        )
        assert resp.status_code == 422, f"Expected 422 for {bad_dt}"
        assert "date_time" in resp.json()["errors"]


def test_malformed_email_validation(client: TestClient) -> None:
    """Regression test: malformed emails with double/leading dots must fail."""
    ev = _create_sample_event(client, capacity=5)
    for bad_email in [
        "user@bad..domain.com",
        "..user@example.com",
        "user.@example.com",
        "user@.com",
        "user@-example.com",
        "plainaddress",
        "",
    ]:
        resp = client.post(
            f"/api/events/{ev['id']}/rsvps",
            json={"name": "Alice", "email": bad_email, "status": "yes"},
        )
        assert resp.status_code == 422, f"Expected 422 for {bad_email!r}"
        assert "email" in resp.json()["errors"]


def test_capacity_enforcement_and_full_event_rules(client: TestClient) -> None:
    ev = _create_sample_event(client, capacity=2)
    eid = ev["id"]

    # Fill capacity with 2 'yes' RSVPs
    r1 = client.post(
        f"/api/events/{eid}/rsvps",
        json={"name": "Alice", "email": "Alice@Example.com", "status": "yes"},
    )
    assert r1.status_code == 200
    assert r1.json()["event"]["yes_count"] == 1
    assert r1.json()["event"]["is_full"] is False

    r2 = client.post(
        f"/api/events/{eid}/rsvps",
        json={"name": "Bob", "email": "bob@example.com", "status": "yes"},
    )
    assert r2.status_code == 200
    assert r2.json()["event"]["yes_count"] == 2
    assert r2.json()["event"]["spots_remaining"] == 0
    assert r2.json()["event"]["is_full"] is True

    # 3rd new 'yes' RSVP must be blocked with 409 and 'Event full'
    r3 = client.post(
        f"/api/events/{eid}/rsvps",
        json={"name": "Charlie", "email": "charlie@example.com", "status": "yes"},
    )
    assert r3.status_code == 409
    assert "Event full" in r3.json()["detail"]

    # A new 'no' RSVP is still allowed when full
    r4 = client.post(
        f"/api/events/{eid}/rsvps",
        json={"name": "Dana", "email": "dana@example.com", "status": "no"},
    )
    assert r4.status_code == 200
    assert r4.json()["event"]["no_count"] == 1
    assert r4.json()["event"]["yes_count"] == 2

    # Existing 'no' attendee switching to 'yes' while full must be blocked
    r4_flip = client.post(
        f"/api/events/{eid}/rsvps",
        json={"name": "Dana", "email": "dana@example.com", "status": "yes"},
    )
    assert r4_flip.status_code == 409

    # Existing 'yes' attendee updating their name while full must succeed
    r1_update = client.post(
        f"/api/events/{eid}/rsvps",
        json={"name": "Alice Smith", "email": "alice@example.com", "status": "yes"},
    )
    assert r1_update.status_code == 200
    assert r1_update.json()["rsvp"]["name"] == "Alice Smith"
    assert r1_update.json()["event"]["yes_count"] == 2

    # Existing 'yes' attendee switching to 'no' frees up a spot
    r1_cancel = client.post(
        f"/api/events/{eid}/rsvps",
        json={"name": "Alice Smith", "email": "alice@example.com", "status": "no"},
    )
    assert r1_cancel.status_code == 200
    assert r1_cancel.json()["event"]["yes_count"] == 1
    assert r1_cancel.json()["event"]["is_full"] is False

    # Now Charlie can claim the newly opened spot
    r3_retry = client.post(
        f"/api/events/{eid}/rsvps",
        json={"name": "Charlie", "email": "charlie@example.com", "status": "yes"},
    )
    assert r3_retry.status_code == 200
    assert r3_retry.json()["event"]["yes_count"] == 2
    assert r3_retry.json()["event"]["is_full"] is True


def test_cannot_lower_capacity_below_yes_count(client: TestClient) -> None:
    ev = _create_sample_event(client, capacity=3)
    eid = ev["id"]
    for idx in range(2):
        client.post(
            f"/api/events/{eid}/rsvps",
            json={
                "name": f"Guest {idx}",
                "email": f"g{idx}@example.com",
                "status": "yes",
            },
        )

    resp = client.put(
        f"/api/events/{eid}",
        json={
            "title": ev["title"],
            "description": ev["description"],
            "date_time": ev["date_time"],
            "location": ev["location"],
            "capacity": 1,
        },
    )
    assert resp.status_code == 400
    assert "confirmed 'yes' RSVP" in resp.json()["detail"]


def test_public_event_detail_masks_attendee_emails(client: TestClient) -> None:
    """Privacy regression test: public GET must mask raw attendee emails."""
    ev = _create_sample_event(client, capacity=5)
    eid = ev["id"]

    post_res = client.post(
        f"/api/events/{eid}/rsvps",
        json={
            "name": "Zuhal Colak",
            "email": "zuhal.colak@example.com",
            "status": "yes",
        },
    )
    assert post_res.status_code == 200
    # Submitter's own receipt contains normalized email; public list masks it
    assert post_res.json()["rsvp"]["email"] == "zuhal.colak@example.com"
    assert post_res.json()["event"]["rsvps"][0]["email"] == "z***k@example.com"

    detail = client.get(f"/api/events/{eid}").json()
    assert detail["rsvps"][0]["email"] == "z***k@example.com"
    assert "zuhal.colak@example.com" not in str(detail)


def test_delete_rsvp_frees_capacity(client: TestClient) -> None:
    ev = _create_sample_event(client, capacity=1)
    eid = ev["id"]
    r = client.post(
        f"/api/events/{eid}/rsvps",
        json={"name": "Solo", "email": "solo@example.com", "status": "yes"},
    )
    rsvp_id = r.json()["rsvp"]["id"]
    assert r.json()["event"]["is_full"] is True

    del_res = client.delete(f"/api/events/{eid}/rsvps/{rsvp_id}")
    assert del_res.status_code == 200
    assert client.delete(f"/api/events/{eid}/rsvps/{rsvp_id}").status_code == 404

    detail = client.get(f"/api/events/{eid}").json()
    assert detail["yes_count"] == 0
    assert detail["is_full"] is False


def test_concurrent_rsvp_capacity_race(client: TestClient) -> None:
    """Stress test: 10 concurrent 'yes' RSVPs for capacity=3 must admit exactly 3."""
    ev = _create_sample_event(client, capacity=3)
    eid = ev["id"]

    def submit(idx: int) -> int:
        res = client.post(
            f"/api/events/{eid}/rsvps",
            json={
                "name": f"Racer {idx}",
                "email": f"racer{idx}@example.com",
                "status": "yes",
            },
        )
        return res.status_code

    with ThreadPoolExecutor(max_workers=10) as pool:
        statuses = list(pool.map(submit, range(10)))

    assert statuses.count(200) == 3
    assert statuses.count(409) == 7
    assert 500 not in statuses

    detail = client.get(f"/api/events/{eid}").json()
    assert detail["yes_count"] == 3
    assert detail["is_full"] is True
