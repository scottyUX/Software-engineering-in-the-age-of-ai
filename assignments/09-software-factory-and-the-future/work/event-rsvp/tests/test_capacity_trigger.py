"""Database tests for the RSVP migrations, run against a real PostgreSQL 16.

    pip install pgserver psycopg2-binary pytest
    pytest tests/test_capacity_trigger.py              # with the fix
    RSVP_SKIP_FIX=1 pytest tests/test_capacity_trigger.py   # Bolt's original trigger

pgserver downloads nothing at runtime: it ships PostgreSQL binaries in the wheel.
"""

import os
import shutil
import tempfile
import threading
import time
from pathlib import Path

import pgserver
import psycopg2
import pytest

MIGRATIONS = sorted((Path(__file__).parent.parent / "supabase" / "migrations").glob("*.sql"))
FIX = "20261210010500_fix_capacity_trigger.sql"
SUPABASE_STUBS = """
DO $$ BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN CREATE ROLE anon; END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'authenticated') THEN
    CREATE ROLE authenticated;
  END IF;
END $$;
"""


@pytest.fixture(scope="module")
def uri():
    data = tempfile.mkdtemp(prefix="rsvp-pg-")
    srv = pgserver.get_server(data, cleanup_mode="stop")
    conn = psycopg2.connect(srv.get_uri())
    conn.autocommit = True
    with conn.cursor() as cur:
        cur.execute(SUPABASE_STUBS)
        for m in MIGRATIONS:
            if os.environ.get("RSVP_SKIP_FIX") and m.name == FIX:
                continue
            cur.execute(m.read_text())
    conn.close()
    yield srv.get_uri()
    srv.cleanup()
    shutil.rmtree(data, ignore_errors=True)


def _connect(uri):
    conn = psycopg2.connect(uri)
    conn.autocommit = True
    return conn


def _event(conn, capacity):
    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO events (title, location, starts_at, capacity) "
            "VALUES ('t', 'l', now() + interval '1 day', %s) RETURNING id",
            (capacity,),
        )
        return cur.fetchone()[0]


def _rsvp(conn, event_id, name, email, status="yes", token=None):
    with conn.cursor() as cur:
        cur.execute("SELECT rsvp_submit(%s, %s, %s, %s, %s)", (event_id, name, email, status, token))
        return cur.fetchone()[0]


def _yes_count(conn, event_id):
    with conn.cursor() as cur:
        cur.execute("SELECT count(*) FROM rsvps WHERE event_id = %s AND status = 'yes'", (event_id,))
        return cur.fetchone()[0]


def test_capacity_blocks_extra_yes(uri):
    conn = _connect(uri)
    ev = _event(conn, 1)
    _rsvp(conn, ev, "Alice", "alice@example.com")
    with pytest.raises(psycopg2.Error, match="Event full"):
        _rsvp(conn, ev, "Bob", "bob@example.com")
    _rsvp(conn, ev, "Bob", "bob@example.com", status="no")  # "no" is always allowed


def test_confirmed_guest_can_update_own_reply_when_full(uri):
    conn = _connect(uri)
    ev = _event(conn, 1)
    token = _rsvp(conn, ev, "Carol", "carol@example.com")
    _rsvp(conn, ev, "Carol Smith", "carol@example.com", token=token)  # same yes, new name
    with conn.cursor() as cur:
        cur.execute("SELECT name FROM rsvps WHERE event_id = %s", (ev,))
        assert cur.fetchone()[0] == "Carol Smith"


def test_concurrent_yes_replies_cannot_overbook(uri):
    setup = _connect(uri)
    ev = _event(setup, 1)
    a, b = psycopg2.connect(uri), psycopg2.connect(uri)  # explicit transactions
    errors = []

    a.cursor().execute(
        "SELECT rsvp_submit(%s, 'A', 'a@example.com', 'yes', NULL)", (ev,)
    )  # A holds its transaction open

    def second():
        try:
            b.cursor().execute("SELECT rsvp_submit(%s, 'B', 'b@example.com', 'yes', NULL)", (ev,))
            b.commit()
        except psycopg2.Error as exc:
            errors.append(str(exc))
            b.rollback()

    t = threading.Thread(target=second)
    t.start()
    time.sleep(1.0)  # B is now either blocked on A's lock (fixed) or already done (bug)
    a.commit()
    t.join(10)
    assert _yes_count(setup, ev) == 1, "event with capacity 1 ended up overbooked"
    assert errors and "Event full" in errors[0]
