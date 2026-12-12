import datetime as _dt
from contextlib import closing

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


# --- Validation (Task 2) -----------------------------------------------------


def _count_rows(table):
    """Count rows straight from the isolated test database."""
    with closing(main.get_db()) as conn:
        return conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]


def _error_messages(response):
    """Collect the human-readable messages from a 422 validation response."""
    return [err["msg"] for err in response.json()["detail"]]


def test_valid_habit_name_accepted():
    r = client.post("/habits", json={"name": "Drink water"})
    assert r.status_code == 200
    assert r.json() == {"id": r.json()["id"], "name": "Drink water"}
    assert _count_rows("habits") == 1


@pytest.mark.parametrize("name", ["", " ", "   ", "\t", "\n", " \t\n "])
def test_blank_habit_name_rejected(name):
    r = client.post("/habits", json={"name": name})
    assert r.status_code == 422
    assert any("must not be empty or whitespace-only" in m for m in _error_messages(r))
    assert r.json()["detail"][0]["loc"] == ["body", "name"]
    assert _count_rows("habits") == 0


@pytest.mark.parametrize(
    "payload, error_type",
    [
        ({}, "missing"),
        ({"name": None}, "string_type"),
        ({"name": 123}, "string_type"),
        ({"name": ["Read"]}, "string_type"),
        ({"name": True}, "string_type"),
    ],
)
def test_missing_null_or_non_string_name_rejected(payload, error_type):
    r = client.post("/habits", json=payload)
    assert r.status_code == 422
    assert r.json()["detail"][0]["type"] == error_type
    assert r.json()["detail"][0]["loc"] == ["body", "name"]
    assert _count_rows("habits") == 0


@pytest.mark.parametrize("day", ["2026-09-22", "2027-01-01", "2026-12-31"])
def test_valid_iso_day_accepted(day):
    hid = _new_habit()
    r = client.post(f"/habits/{hid}/checkin", json={"day": day})
    assert r.status_code == 200
    assert r.json() == {"habit_id": hid, "day": day}
    assert client.get(f"/habits/{hid}/checkins").json() == [day]


def test_valid_leap_day_accepted():
    hid = _new_habit()
    r = client.post(f"/habits/{hid}/checkin", json={"day": "2028-02-29"})
    assert r.status_code == 200
    assert r.json() == {"habit_id": hid, "day": "2028-02-29"}


@pytest.mark.parametrize(
    "day",
    [
        "",
        " ",
        "not-a-date",
        "2026/09/22",
        "22-09-2026",
        "20260922",  # compact ISO: accepted by fromisoformat() on 3.11+
        "2026-09-22T00:00:00",
        "2026-09-22 ",
        " 2026-09-22",
        "2026-09-22\n",
        "2026-W39-2",
        "+2026-09-22",
        "２０２６-０９-２２",  # full-width digits match \d but not [0-9]
    ],
)
def test_malformed_day_format_rejected(day):
    hid = _new_habit()
    r = client.post(f"/habits/{hid}/checkin", json={"day": day})
    assert r.status_code == 422
    assert any("YYYY-MM-DD" in m for m in _error_messages(r))
    assert r.json()["detail"][0]["loc"] == ["body", "day"]
    assert _count_rows("checkins") == 0


@pytest.mark.parametrize("day", ["2026-9-22", "2026-09-2", "2026-9-2", "26-09-22"])
def test_non_zero_padded_day_rejected(day):
    hid = _new_habit()
    r = client.post(f"/habits/{hid}/checkin", json={"day": day})
    assert r.status_code == 422
    assert any("YYYY-MM-DD" in m for m in _error_messages(r))
    assert _count_rows("checkins") == 0


@pytest.mark.parametrize(
    "day",
    [
        "2026-13-01",  # month 13
        "2026-00-10",  # month 0
        "2026-09-00",  # day 0
        "2026-09-31",  # September has 30 days
        "2026-01-32",  # day 32
        "0000-01-01",  # year 0 does not exist
        "2027-02-29",  # 2027 is not a leap year
        "2100-02-29",  # divisible by 100 but not 400: not a leap year
    ],
)
def test_impossible_calendar_day_rejected(day):
    hid = _new_habit()
    r = client.post(f"/habits/{hid}/checkin", json={"day": day})
    assert r.status_code == 422
    assert any("not a valid calendar date" in m for m in _error_messages(r))
    assert _count_rows("checkins") == 0


def test_leap_day_in_year_divisible_by_400_accepted():
    hid = _new_habit()
    r = client.post(f"/habits/{hid}/checkin", json={"day": "2000-02-29"})
    assert r.status_code == 200


@pytest.mark.parametrize(
    "payload, error_type",
    [
        ({}, "missing"),
        ({"day": None}, "string_type"),
        ({"day": 20260922}, "string_type"),
        ({"day": ["2026-09-22"]}, "string_type"),
        ({"day": {"year": 2026}}, "string_type"),
    ],
)
def test_missing_null_or_non_string_day_rejected(payload, error_type):
    hid = _new_habit()
    r = client.post(f"/habits/{hid}/checkin", json=payload)
    assert r.status_code == 422
    assert r.json()["detail"][0]["type"] == error_type
    assert r.json()["detail"][0]["loc"] == ["body", "day"]
    assert _count_rows("checkins") == 0


def test_rejected_requests_write_nothing():
    hid = _new_habit("Kept")
    client.post(f"/habits/{hid}/checkin", json={"day": "2026-09-22"})
    habits_before = _count_rows("habits")
    checkins_before = _count_rows("checkins")

    bad_habits = [{"name": ""}, {"name": "  "}, {"name": None}, {}]
    bad_checkins = [{"day": ""}, {"day": "2026-02-30"}, {"day": "2026-9-1"}, {}]
    for payload in bad_habits:
        assert client.post("/habits", json=payload).status_code == 422
    for payload in bad_checkins:
        r = client.post(f"/habits/{hid}/checkin", json=payload)
        assert r.status_code == 422

    assert _count_rows("habits") == habits_before
    assert _count_rows("checkins") == checkins_before
    assert client.get(f"/habits/{hid}/checkins").json() == ["2026-09-22"]


def test_invalid_day_for_unknown_habit_is_still_validation_error():
    # Body validation runs before the handler, so nothing reaches the database.
    r = client.post("/habits/99999/checkin", json={"day": "2026-02-30"})
    assert r.status_code == 422


def test_future_and_duplicate_days_still_accepted():
    hid = _new_habit()
    for _ in range(2):
        r = client.post(f"/habits/{hid}/checkin", json={"day": "2099-12-31"})
        assert r.status_code == 200
    assert client.get(f"/habits/{hid}/checkins").json() == ["2099-12-31"] * 2


def test_streak_unaffected_by_rejected_checkins(today):
    hid = _new_habit()
    _checkin(hid, FIXED_TODAY)
    _checkin(hid, FIXED_TODAY - _dt.timedelta(days=1))
    # Malformed variants of yesterday's neighbours must not slip in.
    for bad in ["2026-9-20", "2026-09-20 ", "20260920"]:
        r = client.post(f"/habits/{hid}/checkin", json={"day": bad})
        assert r.status_code == 422
    assert _streak(hid) == 2
    _checkin(hid, FIXED_TODAY - _dt.timedelta(days=2))
    assert _streak(hid) == 3
