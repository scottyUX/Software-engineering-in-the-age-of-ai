import sqlite3

from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_shorten_and_redirect():
    r = client.post("/shorten", json={"url": "https://example.com"})
    assert r.status_code == 200
    code = r.json()["code"]
    assert code
    r2 = client.get(f"/{code}", follow_redirects=False)
    assert r2.status_code == 307
    assert r2.headers["location"] == "https://example.com"


def test_rejects_bad_url():
    r = client.post("/shorten", json={"url": "ftp://nope"})
    assert r.status_code == 400


def test_unknown_code_404():
    r = client.get("/does-not-exist", follow_redirects=False)
    assert r.status_code == 404


# --- Task 2: Click Counter ---

def test_stats_initial_count():
    r = client.post("/shorten", json={"url": "https://initial-count.example.com"})
    code = r.json()["code"]
    s = client.get(f"/stats/{code}")
    assert s.status_code == 200
    body = s.json()
    assert body["url"] == "https://initial-count.example.com"
    assert body["clicks"] == 0


def test_stats_increments_on_visit():
    r = client.post("/shorten", json={"url": "https://visit-counter.example.com"})
    code = r.json()["code"]
    client.get(f"/{code}", follow_redirects=False)
    client.get(f"/{code}", follow_redirects=False)
    client.get(f"/{code}", follow_redirects=False)
    s = client.get(f"/stats/{code}")
    assert s.status_code == 200
    assert s.json()["clicks"] == 3


def test_stats_independent_counters():
    r1 = client.post("/shorten", json={"url": "https://counter-a.example.com"})
    r2 = client.post("/shorten", json={"url": "https://counter-b.example.com"})
    code_a = r1.json()["code"]
    code_b = r2.json()["code"]
    client.get(f"/{code_a}", follow_redirects=False)
    client.get(f"/{code_a}", follow_redirects=False)
    client.get(f"/{code_b}", follow_redirects=False)
    assert client.get(f"/stats/{code_a}").json()["clicks"] == 2
    assert client.get(f"/stats/{code_b}").json()["clicks"] == 1


def test_stats_unknown_code_returns_404():
    s = client.get("/stats/nonexistent-code")
    assert s.status_code == 404


def test_stats_migration_backward_compat(tmp_path, monkeypatch):
    import main as main_module

    # Build a DB with the original schema (no clicks column) containing one existing link
    old_db = tmp_path / "legacy.db"
    conn = sqlite3.connect(str(old_db))
    conn.execute(
        """CREATE TABLE links (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT UNIQUE,
            url  TEXT NOT NULL
        )"""
    )
    conn.execute("INSERT INTO links (code, url) VALUES ('compat1', 'https://legacy.example.com')")
    conn.commit()
    conn.close()

    # Point the app at the legacy DB and run the migration
    monkeypatch.setattr(main_module, "DB_PATH", old_db)
    main_module.init_db()

    compat_client = TestClient(app)

    # Existing link must report clicks=0 after migration
    s = compat_client.get("/stats/compat1")
    assert s.status_code == 200
    assert s.json()["url"] == "https://legacy.example.com"
    assert s.json()["clicks"] == 0

    # A redirect visit must increment the counter to 1
    r = compat_client.get("/compat1", follow_redirects=False)
    assert r.status_code == 307

    s2 = compat_client.get("/stats/compat1")
    assert s2.status_code == 200
    assert s2.json()["clicks"] == 1
