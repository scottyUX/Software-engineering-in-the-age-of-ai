import datetime as _dt

import pytest
from fastapi.testclient import TestClient

import main
from main import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def isolated_db(tmp_path, monkeypatch):
    """Point the app at a fresh, initialized SQLite file for every test.

    get_db() reads main.DB_PATH on each call, so patching it redirects all
    requests away from the persistent habits.db, which is never touched.
    """
    monkeypatch.setattr(main, "DB_PATH", tmp_path / "test_habits.db")
    main.init_db()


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


# --- Streak (Task 1) ---------------------------------------------------------

FIXED_TODAY = _dt.date(2026, 9, 22)


@pytest.fixture
def today(monkeypatch):
    """Pin "today" so streak tests don't depend on the real clock."""

    def _set(day=FIXED_TODAY):
        monkeypatch.setattr(main, "_today", lambda: day)
        return day

    _set()
    return _set


def _new_habit(name="Streak habit"):
    return client.post("/habits", json={"name": name}).json()["id"]


def _checkin(hid, day):
    r = client.post(f"/habits/{hid}/checkin", json={"day": day.isoformat()})
    assert r.status_code == 200


def _streak(hid):
    r = client.get(f"/habits/{hid}/streak")
    assert r.status_code == 200
    body = r.json()
    assert body["habit_id"] == hid
    return body["streak"]


def _days_back(end, n):
    return [end - _dt.timedelta(days=i) for i in range(n)]


def test_streak_no_checkins_is_zero(today):
    hid = _new_habit()
    assert _streak(hid) == 0


def test_streak_checkin_today_only(today):
    hid = _new_habit()
    _checkin(hid, FIXED_TODAY)
    assert _streak(hid) == 1


def test_streak_consecutive_days(today):
    hid = _new_habit()
    for d in _days_back(FIXED_TODAY, 5):
        _checkin(hid, d)
    assert _streak(hid) == 5


def test_streak_stops_at_gap(today):
    hid = _new_habit()
    # today, yesterday, then a missing day, then two more older days
    for offset in (0, 1, 3, 4):
        _checkin(hid, FIXED_TODAY - _dt.timedelta(days=offset))
    assert _streak(hid) == 2


def test_streak_zero_without_checkin_today(today):
    hid = _new_habit()
    for offset in (1, 2, 3):
        _checkin(hid, FIXED_TODAY - _dt.timedelta(days=offset))
    assert _streak(hid) == 0


def test_streak_unknown_habit_404(today):
    _new_habit()  # make sure the lookup isn't trivially against an empty table
    existing = {h["id"] for h in client.get("/habits").json()}
    unknown_id = max(existing) + 1
    assert unknown_id not in existing
    r = client.get(f"/habits/{unknown_id}/streak")
    assert r.status_code == 404
    assert r.json() == {"detail": "unknown habit"}


def test_streak_duplicate_checkins_count_once(today):
    hid = _new_habit()
    # The checkin endpoint accepts duplicates; the streak must not double-count.
    _checkin(hid, FIXED_TODAY)
    _checkin(hid, FIXED_TODAY)
    _checkin(hid, FIXED_TODAY - _dt.timedelta(days=1))
    _checkin(hid, FIXED_TODAY - _dt.timedelta(days=1))
    assert (
        client.get(f"/habits/{hid}/checkins").json().count(FIXED_TODAY.isoformat()) == 2
    )
    assert _streak(hid) == 2


def test_streak_ignores_future_checkins(today):
    hid = _new_habit()
    _checkin(hid, FIXED_TODAY)
    _checkin(hid, FIXED_TODAY + _dt.timedelta(days=1))
    _checkin(hid, FIXED_TODAY + _dt.timedelta(days=2))
    assert _streak(hid) == 1


def test_streak_only_future_checkins_is_zero(today):
    hid = _new_habit()
    _checkin(hid, FIXED_TODAY + _dt.timedelta(days=1))
    assert _streak(hid) == 0


@pytest.mark.parametrize(
    "pinned_today, length",
    [
        (_dt.date(2026, 10, 2), 4),  # crosses Sep 30 -> Oct 1
        (_dt.date(2027, 1, 2), 5),  # crosses Dec 31 -> Jan 1 (year boundary)
        (_dt.date(2028, 3, 1), 3),  # crosses leap day Feb 29, 2028
        (_dt.date(2027, 3, 1), 2),  # non-leap year: Feb 28 -> Mar 1
    ],
)
def test_streak_across_date_boundaries(today, pinned_today, length):
    today(pinned_today)
    hid = _new_habit()
    for d in _days_back(pinned_today, length):
        _checkin(hid, d)
    assert _streak(hid) == length


def test_streak_does_not_include_other_habits(today):
    hid_a = _new_habit("A")
    hid_b = _new_habit("B")
    for d in _days_back(FIXED_TODAY, 3):
        _checkin(hid_a, d)
    _checkin(hid_b, FIXED_TODAY)
    assert _streak(hid_a) == 3
    assert _streak(hid_b) == 1


def test_streak_at_date_min_does_not_overflow(today):
    # Regression: walking back from date.min must stop instead of raising
    # OverflowError on `date.min - timedelta(days=1)`.
    today(_dt.date.min)
    hid = _new_habit()
    _checkin(hid, _dt.date.min)
    assert _streak(hid) == 1


def test_streak_reaching_date_min_counts_all_days(today):
    pinned = _dt.date.min + _dt.timedelta(days=2)
    today(pinned)
    hid = _new_habit()
    for d in _days_back(pinned, 3):
        _checkin(hid, d)
    assert _streak(hid) == 3
