import pytest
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


def _create(*ingredients):
    r = client.post("/recipes", json={"title": "Shopping", "ingredients": list(ingredients)})
    return r.json()["id"]


def test_shopping_list_merges_and_deduplicates():
    a = _create(" Flour ", "milk", "flour")
    b = _create("Eggs", "MILK", "FLOUR", "salt")
    r = client.get("/shopping-list", params={"ids": f"{a},{b}"})
    assert r.status_code == 200
    assert r.json() == {"ingredients": ["Flour", "milk", "Eggs", "salt"]}


def test_shopping_list_follows_requested_id_order():
    a, b = _create("flour"), _create("eggs", "Flour")
    r = client.get("/shopping-list", params={"ids": f"{b}, {a},{b}"})
    assert r.status_code == 200
    assert r.json() == {"ingredients": ["eggs", "Flour"]}


def test_shopping_list_missing_ids_param_422():
    assert client.get("/shopping-list").status_code == 422


@pytest.mark.parametrize("ids", ["", " ", ",", "1,,2", "1,", "abc", "1,x", "1.5", "1_0"])
def test_shopping_list_invalid_ids_422(ids):
    assert client.get("/shopping-list", params={"ids": ids}).status_code == 422


def test_shopping_list_unknown_ids_404_names_missing():
    known, huge = _create("flour"), 10**30  # huge: outside SQLite's integer range
    r = client.get("/shopping-list", params={"ids": f"-1,{known},{huge}"})
    assert r.status_code == 404
    assert r.json()["detail"] == f"unknown recipe ids: -1, {huge}"


def test_list_recipes():
    client.post("/recipes", json={"title": "Toast"})
    r = client.get("/recipes")
    assert r.status_code == 200
    assert any(rec["title"] == "Toast" for rec in r.json())


def test_unknown_recipe_404():
    r = client.get("/recipes/99999")
    assert r.status_code == 404
