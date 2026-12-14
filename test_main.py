from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

import main
from main import app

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


# --- streak -----------------------------------------------------------------


def _habit_with_checkins(days):
    hid = client.post("/habits", json={"name": "Streak test"}).json()["id"]
    for d in days:
        client.post(f"/habits/{hid}/checkin", json={"day": d.isoformat()})
    return hid


def test_streak_unknown_habit_404():
    assert client.get("/habits/99999/streak").status_code == 404


def test_streak_no_checkins_is_zero():
    hid = _habit_with_checkins([])
    assert client.get(f"/habits/{hid}/streak").json()["streak"] == 0


def test_streak_counts_consecutive_days_through_today():
    today = date.today()
    hid = _habit_with_checkins([today - timedelta(days=i) for i in range(3)])
    assert client.get(f"/habits/{hid}/streak").json()["streak"] == 3


def test_streak_breaks_on_gap():
    today = date.today()
    hid = _habit_with_checkins(
        [today, today - timedelta(days=1), today - timedelta(days=3)]
    )
    assert client.get(f"/habits/{hid}/streak").json()["streak"] == 2


def test_streak_zero_if_no_checkin_today():
    yesterday = date.today() - timedelta(days=1)
    hid = _habit_with_checkins([yesterday, yesterday - timedelta(days=1)])
    assert client.get(f"/habits/{hid}/streak").json()["streak"] == 0


def test_streak_ignores_duplicate_checkins():
    today = date.today()
    hid = _habit_with_checkins([today, today, today])
    assert client.get(f"/habits/{hid}/streak").json()["streak"] == 1


def test_streak_ignores_future_days():
    hid = _habit_with_checkins([date.today() + timedelta(days=1)])
    assert client.get(f"/habits/{hid}/streak").json()["streak"] == 0


def test_streak_uses_injected_today(monkeypatch):
    fixed = date(2030, 1, 10)
    monkeypatch.setattr(main, "_today", lambda: fixed)
    hid = _habit_with_checkins([fixed, fixed - timedelta(days=1)])
    assert client.get(f"/habits/{hid}/streak").json()["streak"] == 2


# --- validation -------------------------------------------------------------


@pytest.mark.parametrize("name", ["", "   ", "\t\n"])
def test_create_habit_rejects_blank_name(name):
    r = client.post("/habits", json={"name": name})
    assert r.status_code == 422
    assert "empty" in r.text


def test_create_habit_rejects_too_long_name():
    r = client.post("/habits", json={"name": "x" * 101})
    assert r.status_code == 422


def test_create_habit_trims_name():
    r = client.post("/habits", json={"name": "  Meditate  "})
    assert r.status_code == 200
    assert r.json()["name"] == "Meditate"


def test_create_habit_rejects_missing_name():
    assert client.post("/habits", json={}).status_code == 422


@pytest.mark.parametrize(
    "day", ["", "not-a-date", "2026-13-01", "2026-02-30", "22/09/2026", "2026-9-22x"]
)
def test_checkin_rejects_malformed_day(day):
    hid = client.post("/habits", json={"name": "Validation"}).json()["id"]
    r = client.post(f"/habits/{hid}/checkin", json={"day": day})
    assert r.status_code == 422
    assert "ISO date" in r.text
    assert client.get(f"/habits/{hid}/checkins").json() == []


def test_checkin_valid_day_still_works():
    hid = client.post("/habits", json={"name": "Validation ok"}).json()["id"]
    r = client.post(f"/habits/{hid}/checkin", json={"day": "2026-09-22"})
    assert r.status_code == 200


def test_checkin_unknown_habit_with_bad_day_is_422_not_404():
    # Body validation runs before the handler; documents this ordering.
    r = client.post("/habits/99999/checkin", json={"day": "nope"})
    assert r.status_code == 422
