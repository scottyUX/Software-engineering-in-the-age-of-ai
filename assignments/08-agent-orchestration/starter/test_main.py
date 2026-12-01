from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_create_and_get_recipe():
    r = client.post(
        "/recipes",
        json={"title": "Pancakes", "ingredients": ["flour", "milk"], "tags": ["breakfast"]},
    )
    assert r.status_code == 200
    rid = r.json()["id"]
    r2 = client.get(f"/recipes/{rid}")
    assert r2.status_code == 200
    assert r2.json()["title"] == "Pancakes"
    assert r2.json()["tags"] == ["breakfast"]


def test_list_recipes():
    client.post("/recipes", json={"title": "Toast"})
    r = client.get("/recipes")
    assert r.status_code == 200
    assert any(rec["title"] == "Toast" for rec in r.json())


def _create_tagged(tags):
    r = client.post("/recipes", json={"title": "Tagged", "tags": tags})
    assert r.status_code == 200
    return r.json()["id"]


def _listed_ids(**params):
    r = client.get("/recipes", params=params)
    assert r.status_code == 200
    return {rec["id"] for rec in r.json()}


def test_no_tag_returns_all_recipes():
    created = {_create_tagged(["breakfast"]), _create_tagged(["dinner"]), _create_tagged([])}
    assert created <= _listed_ids()


def test_tag_filter_matches_exact_whole_tag():
    match = _create_tagged(["quick", "breakfast"])
    others = {
        _create_tagged(["breakfast-ish"]),
        _create_tagged(["second breakfast"]),
        _create_tagged([]),
    }
    ids = _listed_ids(tag="breakfast")
    assert match in ids
    assert not others & ids


def test_tag_filter_ignores_case_and_surrounding_whitespace():
    match = _create_tagged([" BreakFast "])
    assert match in _listed_ids(tag="breakfast")
    assert match in _listed_ids(tag="  BREAKFAST ")


def test_unused_tag_returns_empty_list():
    r = client.get("/recipes", params={"tag": "no-recipe-has-this-tag"})
    assert r.status_code == 200
    assert r.json() == []


def test_blank_tag_is_422():
    for blank in ("", "   ", "\t"):
        assert client.get("/recipes", params={"tag": blank}).status_code == 422


def test_unknown_recipe_404():
    r = client.get("/recipes/99999")
    assert r.status_code == 404
