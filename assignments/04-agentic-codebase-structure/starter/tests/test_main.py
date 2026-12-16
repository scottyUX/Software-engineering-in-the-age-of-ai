
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


# Original tests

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


# Click counter feature tests

def test_click_counter():
    r = client.post(
        "/shorten",
        json={"url": "https://click-test.example.com"}
    )
    assert r.status_code == 200
    code = r.json()["code"]

    client.get(f"/{code}", follow_redirects=False)
    client.get(f"/{code}", follow_redirects=False)

    stats = client.get(f"/stats/{code}")

    assert stats.status_code == 200
    assert stats.json() == {
        "url": "https://click-test.example.com",
        "clicks": 2
    }


def test_unknown_stats_code_404():
    r = client.get("/stats/unknown-code")
    assert r.status_code == 404
