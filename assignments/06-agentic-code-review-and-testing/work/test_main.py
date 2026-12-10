from datetime import date

import pytest
from fastapi.testclient import TestClient

import main
from main import app, current_streak, today

client = TestClient(app)


def test_create_and_list_habit():
    r = client.post("/habits", json={"name": "Read 20 minutes"})
    assert r.status_code == 200
    hid = r.json()["id"]
    r2 = client.get("/habits")
    assert r2.status_code == 200
    assert any(h["id"] == hid for h in r2.json())


def test_checkin_flow():
    hid = client.post("/habits", json={"name": "Stretch"}).json()["id"]
    r = client.post(f"/habits/{hid}/checkin", json={"day": "2026-09-22"})
    assert r.status_code == 200
    r2 = client.get(f"/habits/{hid}/checkins")
    assert r2.json() == ["2026-09-22"]


def test_checkin_unknown_habit_404():
    r = client.post("/habits/99999/checkin", json={"day": "2026-09-22"})
    assert r.status_code == 404


# --- streak -------------------------------------------------------------------------

TODAY = date(2026, 9, 22)


@pytest.fixture
def pinned_today():
    app.dependency_overrides[today] = lambda: TODAY
    yield
    app.dependency_overrides.pop(today, None)


def _habit_with(days):
    hid = client.post("/habits", json={"name": "Streak habit"}).json()["id"]
    for d in days:
        client.post(f"/habits/{hid}/checkin", json={"day": d})
    return hid


def test_current_streak_counts_back_from_today():
    days = {date(2026, 9, 20), date(2026, 9, 21), date(2026, 9, 22)}
    assert current_streak(days, TODAY) == 3


def test_current_streak_is_zero_without_checkin_today():
    assert current_streak({date(2026, 9, 21)}, TODAY) == 0


def test_streak_endpoint_stops_at_gap(pinned_today):
    hid = _habit_with(["2026-09-18", "2026-09-20", "2026-09-21", "2026-09-22"])
    r = client.get(f"/habits/{hid}/streak")
    assert r.status_code == 200
    assert r.json() == {"habit_id": hid, "streak": 3}


def test_streak_ignores_duplicate_checkins(pinned_today):
    hid = _habit_with(["2026-09-22", "2026-09-22", "2026-09-21"])
    assert client.get(f"/habits/{hid}/streak").json()["streak"] == 2


def test_streak_new_habit_is_zero(pinned_today):
    hid = _habit_with([])
    assert client.get(f"/habits/{hid}/streak").json()["streak"] == 0


def test_streak_unknown_habit_404():
    assert client.get("/habits/99999/streak").status_code == 404


def test_streak_ignores_future_checkins(pinned_today):
    hid = _habit_with(["2026-09-22", "2026-09-23", "2026-09-24"])
    assert client.get(f"/habits/{hid}/streak").json()["streak"] == 1


def test_streak_uses_real_clock_by_default(monkeypatch):
    # Keep Depends(today) active but freeze date.today() so the test can't race midnight
    # (CodeRabbit review on PR #1).
    class FrozenDate(date):
        @classmethod
        def today(cls):
            return cls(2026, 9, 22)

    monkeypatch.setattr(main, "date", FrozenDate)
    hid = _habit_with(["2026-09-22", "2026-09-21"])
    assert client.get(f"/habits/{hid}/streak").json()["streak"] == 2


# --- validation ---------------------------------------------------------------------


def test_empty_habit_name_rejected():
    r = client.post("/habits", json={"name": ""})
    assert r.status_code == 422


def test_whitespace_habit_name_rejected():
    r = client.post("/habits", json={"name": "   "})
    assert r.status_code == 422
    assert "name must not be empty" in r.text


def test_malformed_day_rejected():
    hid = client.post("/habits", json={"name": "Walk"}).json()["id"]
    r = client.post(f"/habits/{hid}/checkin", json={"day": "yesterday"})
    assert r.status_code == 422
    assert "YYYY-MM-DD" in r.text


def test_impossible_date_rejected():
    hid = client.post("/habits", json={"name": "Walk"}).json()["id"]
    r = client.post(f"/habits/{hid}/checkin", json={"day": "2026-02-30"})
    assert r.status_code == 422


@pytest.mark.parametrize("day", ["20260922", "2026-W39-2", "2026-9-22", " 2026-09-22"])
def test_non_canonical_day_formats_rejected(day):
    hid = client.post("/habits", json={"name": "Walk"}).json()["id"]
    r = client.post(f"/habits/{hid}/checkin", json={"day": day})
    assert r.status_code == 422


def test_habit_name_is_trimmed():
    r = client.post("/habits", json={"name": "  Read  "})
    assert r.status_code == 200
    assert r.json()["name"] == "Read"


def test_overlong_habit_name_rejected():
    r = client.post("/habits", json={"name": "x" * 101})
    assert r.status_code == 422
    assert "at most 100" in r.text
