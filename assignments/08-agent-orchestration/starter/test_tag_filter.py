"""Tests for Task 2 — GET /recipes?tag=<tag>.

The app uses a persistent SQLite file shared by all tests, so every test uses
unique tag values (uuid suffix) to stay independent of existing rows.
"""
import uuid

from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def _tag(name: str) -> str:
    return f"{name}-{uuid.uuid4().hex[:8]}"


def _create(title: str, tags: list[str]) -> int:
    r = client.post("/recipes", json={"title": title, "ingredients": [], "tags": tags})
    assert r.status_code == 200
    return r.json()["id"]


def test_tag_filter_returns_only_matching_recipes():
    breakfast, dinner = _tag("breakfast"), _tag("dinner")
    pancakes = _create("Pancakes", [breakfast])
    soup = _create("Soup", [dinner])

    r = client.get("/recipes", params={"tag": breakfast})
    assert r.status_code == 200
    ids = [rec["id"] for rec in r.json()]
    assert ids == [pancakes]
    assert soup not in ids
    assert all(breakfast in rec["tags"] for rec in r.json())


def test_tag_filter_no_match_returns_empty_list():
    _create("Toast", [_tag("breakfast")])

    r = client.get("/recipes", params={"tag": _tag("nonexistent")})
    assert r.status_code == 200
    assert r.json() == []


def test_tag_filter_matches_recipe_with_multiple_tags():
    breakfast, vegan, quick = _tag("breakfast"), _tag("vegan"), _tag("quick")
    oats = _create("Overnight Oats", [breakfast, vegan, quick])
    tofu = _create("Tofu Scramble", [breakfast, vegan])
    salad = _create("Salad", [vegan])

    def ids_for(tag: str) -> list[int]:
        r = client.get("/recipes", params={"tag": tag})
        assert r.status_code == 200
        return [rec["id"] for rec in r.json()]

    assert ids_for(breakfast) == [oats, tofu]
    assert ids_for(vegan) == [oats, tofu, salad]
    assert ids_for(quick) == [oats]

    # The full tag list is returned unchanged, not just the matched tag.
    r = client.get("/recipes", params={"tag": quick})
    assert r.json()[0]["tags"] == [breakfast, vegan, quick]


def test_tag_filter_is_exact_and_case_sensitive():
    tag = _tag("breakfast")
    rid = _create("Waffles", [tag])

    assert [rec["id"] for rec in client.get("/recipes", params={"tag": tag}).json()] == [rid]
    assert client.get("/recipes", params={"tag": tag.upper()}).json() == []
    assert client.get("/recipes", params={"tag": tag[:-1]}).json() == []


def test_no_tag_param_returns_all_recipes():
    tagged = _create("Eggs", [_tag("breakfast")])
    untagged = _create("Plain Rice", [])

    r = client.get("/recipes")
    assert r.status_code == 200
    ids = [rec["id"] for rec in r.json()]
    assert tagged in ids
    assert untagged in ids
    assert ids == sorted(ids)  # existing ORDER BY id behaviour preserved
