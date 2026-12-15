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


def test_click_counter_tracks_visits():
    target_url = "https://example.com/click-test"
    r = client.post("/shorten", json={"url": target_url})
    assert r.status_code == 200
    code = r.json()["code"]

    stats_before = client.get(f"/stats/{code}")
    assert stats_before.status_code == 200
    assert stats_before.json() == {"url": target_url, "clicks": 0}

    for _ in range(2):
        redir = client.get(f"/{code}", follow_redirects=False)
        assert redir.status_code == 307

    stats_after = client.get(f"/stats/{code}")
    assert stats_after.status_code == 200
    assert stats_after.json() == {"url": target_url, "clicks": 2}


def test_stats_unknown_code_404():
    r = client.get("/stats/does-not-exist")
    assert r.status_code == 404
