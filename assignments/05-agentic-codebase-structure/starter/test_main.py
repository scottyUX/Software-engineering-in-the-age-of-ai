import pytest
from fastapi.testclient import TestClient

import main
from main import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def isolated_db(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DB_PATH", tmp_path / "links.db")
    main.init_db()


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


def test_custom_alias_success():
    r = client.post(
        "/shorten",
        json={"url": "https://example.com/custom", "alias": "my-link"},
    )
    assert r.status_code == 200
    assert r.json() == {"code": "my-link", "short_url": "/my-link"}


def test_generated_alias_preserves_base62():
    r = client.post("/shorten", json={"url": "https://example.com/generated"})
    assert r.status_code == 200
    assert r.json()["code"] == "b"


def test_custom_alias_duplicate():
    client.post(
        "/shorten",
        json={"url": "https://example.com/first", "alias": "duplicate"},
    )
    r = client.post(
        "/shorten",
        json={"url": "https://example.com/second", "alias": "duplicate"},
    )
    assert r.status_code == 409


@pytest.mark.parametrize("alias", ["", "has/slash", "has whitespace"])
def test_custom_alias_invalid(alias):
    r = client.post(
        "/shorten",
        json={"url": "https://example.com", "alias": alias},
    )
    assert r.status_code == 400
