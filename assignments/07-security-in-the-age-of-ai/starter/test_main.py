from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_search_books():
    r = client.get("/books", params={"q": "Python"})
    assert r.status_code == 200
    assert any("Python" in b["title"] for b in r.json())


def test_get_book():
    r = client.get("/books/1")
    assert r.status_code == 200
    assert "title" in r.json()


def test_add_and_list_reviews():
    client.post("/reviews", json={"book_id": 1, "text": "Great read"})
    r = client.get("/reviews/1")
    assert r.status_code == 200
    assert "Great read" in r.json()


def test_search_treats_sql_as_text():
    payload = "zzz' UNION SELECT rootpage, name, sql FROM sqlite_master -- "
    r = client.get("/books", params={"q": payload})
    assert r.status_code == 200
    assert r.json() == []


def test_search_with_quote_does_not_crash():
    assert client.get("/books", params={"q": "O'Reilly"}).status_code == 200


def test_cors_rejects_unlisted_origin():
    r = client.get("/books", headers={"Origin": "https://evil.example"})
    assert "access-control-allow-origin" not in r.headers


def test_cors_allows_listed_origin():
    r = client.get("/books", headers={"Origin": "http://localhost:8000"})
    assert r.headers["access-control-allow-origin"] == "http://localhost:8000"
