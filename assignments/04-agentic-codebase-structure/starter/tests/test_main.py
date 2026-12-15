import uuid
from contextlib import closing

import pytest
from fastapi.testclient import TestClient

import main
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


def test_custom_alias_success():
    alias = f"custom-{uuid.uuid4().hex[:8]}"
    r = client.post("/shorten", json={"url": "https://example.com/custom", "alias": alias})
    assert r.status_code == 200
    data = r.json()
    assert data["code"] == alias
    assert data["short_url"] == f"/{alias}"

    r2 = client.get(f"/{alias}", follow_redirects=False)
    assert r2.status_code == 307
    assert r2.headers["location"] == "https://example.com/custom"


def test_custom_alias_duplicate_conflict_409():
    alias = f"dup-{uuid.uuid4().hex[:8]}"
    r1 = client.post("/shorten", json={"url": "https://example.com/first", "alias": alias})
    assert r1.status_code == 200

    r2 = client.post("/shorten", json={"url": "https://example.com/second", "alias": alias})
    assert r2.status_code == 409
    assert "taken" in r2.json()["detail"].lower()


@pytest.mark.parametrize("alias", ["", "a/b", "has space", "x" * 65, "ünicode", "a.b"])
def test_alias_must_be_a_single_url_safe_segment(alias):
    r = client.post("/shorten", json={"url": "https://example.com", "alias": alias})
    assert r.status_code == 400
    assert "alias" in r.json()["detail"]


@pytest.mark.parametrize("alias", ["docs", "redoc", "openapi.json", "shorten", "DOCS"])
def test_alias_cannot_shadow_existing_routes(alias):
    r = client.post("/shorten", json={"url": "https://example.com", "alias": alias})
    assert r.status_code == 400


def test_generated_code_skips_a_code_held_by_an_alias():
    # Make the next generated code already taken by a custom alias.
    with closing(main.get_db()) as conn:
        row = conn.execute("SELECT seq FROM sqlite_sequence WHERE name = 'links'").fetchone()
    next_code = main.encode((row["seq"] if row else 0) + 2)  # +1 is used by the alias itself
    taken = client.post("/shorten", json={"url": "https://example.com/alias", "alias": next_code})
    assert taken.status_code == 200

    r = client.post("/shorten", json={"url": "https://example.com/auto"})
    assert r.status_code == 200
    code = r.json()["code"]
    assert code != next_code
    assert client.get(f"/{code}", follow_redirects=False).headers["location"] == "https://example.com/auto"
    # the alias still points to its own URL
    assert client.get(f"/{next_code}", follow_redirects=False).headers["location"] == "https://example.com/alias"
