import uuid

import pytest
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def _create(title, ingredients):
    r = client.post("/recipes", json={"title": title, "ingredients": ingredients})
    assert r.status_code == 200
    return r.json()["id"]


def _u(name):
    """Unique ingredient name so tests are independent of the shared DB contents."""
    return f"{name}-{uuid.uuid4().hex[:8]}"


def test_merges_and_deduplicates_ingredients():
    flour, milk, eggs, sugar = _u("flour"), _u("milk"), _u("eggs"), _u("sugar")
    a = _create("Pancakes", [flour, milk, eggs])
    b = _create("Cake", [flour, sugar, eggs])
    r = client.get(f"/shopping-list?ids={a},{b}")
    assert r.status_code == 200
    body = r.json()
    assert body["recipe_ids"] == [a, b]
    # First-seen order, no duplicates.
    assert body["ingredients"] == [flour, milk, eggs, sugar]


def test_dedup_is_case_and_whitespace_insensitive():
    salt = _u("salt")
    a = _create("A", [salt, f"  {salt.upper()} "])
    b = _create("B", [salt.title()])
    r = client.get(f"/shopping-list?ids={a},{b}")
    assert r.status_code == 200
    assert r.json()["ingredients"] == [salt]


def test_single_recipe():
    x, y = _u("x"), _u("y")
    a = _create("Solo", [x, y])
    r = client.get(f"/shopping-list?ids={a}")
    assert r.status_code == 200
    assert r.json()["ingredients"] == [x, y]


def test_duplicate_ids_are_collapsed():
    x = _u("x")
    a = _create("Dup", [x])
    r = client.get(f"/shopping-list?ids={a},{a}, {a}")
    assert r.status_code == 200
    assert r.json() == {"recipe_ids": [a], "ingredients": [x]}


def test_recipe_without_ingredients_and_blank_items():
    x = _u("x")
    a = _create("Empty", [])
    b = _create("Blank", ["", "   ", x])
    r = client.get(f"/shopping-list?ids={a},{b}")
    assert r.status_code == 200
    assert r.json()["ingredients"] == [x]


def test_unknown_recipe_returns_404_with_missing_ids():
    a = _create("Known", [_u("x")])
    r = client.get(f"/shopping-list?ids={a},99999999")
    assert r.status_code == 404
    assert r.json()["detail"]["missing_ids"] == [99999999]


def test_missing_ids_param_is_422():
    r = client.get("/shopping-list")
    assert r.status_code == 422


@pytest.mark.parametrize("ids", ["", "abc", "1,abc", "1,,2", "0", "-3", "1.5", ","])
def test_invalid_ids_are_422(ids):
    r = client.get("/shopping-list", params={"ids": ids})
    assert r.status_code == 422


def test_existing_endpoints_unaffected():
    r = client.get("/recipes")
    assert r.status_code == 200
    assert isinstance(r.json(), list)
