import time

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


def _scaled(rid, factor):
    return client.get(f"/recipes/{rid}/scaled", params={"factor": factor})


def test_scaled_returns_recipe_with_scaled_quantities():
    body = {
        "title": "Crepes",
        "ingredients": ["200 g flour", "2 eggs", "salt"],
        "tags": ["breakfast"],
    }
    rid = client.post("/recipes", json=body).json()["id"]
    r = _scaled(rid, "2")
    assert r.status_code == 200
    assert r.json() == {**body, "id": rid, "ingredients": ["400 g flour", "4 eggs", "salt"]}


def test_scaled_does_not_modify_stored_recipe():
    rid = _create("200 g flour")
    assert _scaled(rid, "3").json()["ingredients"] == ["600 g flour"]
    assert client.get(f"/recipes/{rid}").json()["ingredients"] == ["200 g flour"]


@pytest.mark.parametrize(
    "ingredient, factor, expected",
    [
        ("200 g flour", "1", "200 g flour"),
        ("200 g flour", "0.5", "100 g flour"),
        ("200g flour", "1.5", "300g flour"),
        ("  200 g flour ", "2", "  400 g flour "),
        ("0.1 l milk", "3", "0.3 l milk"),  # exact, no float noise
        ("1.5 kg rice", "2", "3 kg rice"),
        (".5 tsp salt", "3", "1.5 tsp salt"),
        ("1000000 g rice", "1000", "1000000000 g rice"),  # no exponent
        ("1 g saffron", "0.0001", "0.0001 g saffron"),  # not rounded to zero
        ("1/2 cup milk", "3", "1.5 cup milk"),
        ("1 1/2 cups milk", "2", "3 cups milk"),
        ("1-1/2 cups milk", "2", "3 cups milk"),
        ("½ cup milk", "2", "1 cup milk"),
        ("1½ cups milk", "2", "3 cups milk"),
        ("1 ½ cups milk", "2", "3 cups milk"),
        ("1/3 cup oil", "1", "0.333 cup oil"),
        ("1/3 cup oil", "4", "1.333 cup oil"),
        ("2-3 eggs", "2", "4-6 eggs"),
        ("2 to 3 eggs", "2", "4 to 6 eggs"),
        ("2 - 3 eggs", "2", "4 - 6 eggs"),
        ("1/2-3/4 cup milk", "2", "1-1.5 cup milk"),
        ("1-1 1/2 cups milk", "2", "2-3 cups milk"),
        ("200g-300g flour", "2", "400g-600g flour"),
        ("200 g - 300 g flour", "2", "400 g - 600 g flour"),
        ("1 tbsp. to 2 tbsp. oil", "2", "2 tbsp. to 4 tbsp. oil"),
        ("1 cup or 2 cups milk", "2", "2 cup or 4 cups milk"),
        ("2 or 3 eggs", "2", "4 or 6 eggs"),
        ("2—3 eggs", "2", "4—6 eggs"),
        ("2 To 3 eggs", "2", "4 To 6 eggs"),
        ("2to3 eggs", "2", "4to6 eggs"),
        ("1 and 1/2 cups milk", "2", "3 cups milk"),
        ("1 & 1/2 cups milk", "2", "3 cups milk"),
        ("1 and ½ cups milk", "2", "3 cups milk"),
        ("1-½ cups milk", "2", "3 cups milk"),
        ("1 and 1/2 to 2 cups milk", "2", "3 to 4 cups milk"),
        ("1.25 cups milk", "0.333333", "0.417 cups milk"),  # always rounded
        ("1/8 tsp salt", "0.333333", "0.0417 tsp salt"),
        ("1.123456789 g salt", "1.123456", "1.262 g salt"),
        ("0.123456789 g salt", "1", "0.123 g salt"),
        ("0.9999 g salt", "1", "1 g salt"),
        ("0 g salt", "2", "0 g salt"),
        ("3 eggs", "0.3333333333333333", "1 eggs"),
        ("200 g all-purpose flour", "2", "400 g all-purpose flour"),
        ("2 omega-3 eggs", "2", "4 omega-3 eggs"),
        ("2 tomatoes", "2", "4 tomatoes"),
        ("1 14-oz can tomatoes", "2", "2 14-oz can tomatoes"),
        ("1 can (14-16 oz) beans", "2", "2 can (14-16 oz) beans"),
        ("2", "1.5", "3"),
        ("2 400 g cans tomatoes", "2", "4 400 g cans tomatoes"),  # only the leading number
    ],
)
def test_scaled_quantities(ingredient, factor, expected):
    r = _scaled(_create(ingredient), factor)
    assert r.status_code == 200
    assert r.json()["ingredients"] == [expected]


@pytest.mark.parametrize(
    "ingredient",
    [
        "", "salt", "flour (200 g)", "2% milk", "00 flour", "1,000 g flour", "1,5 kg rice",
        "1/0 cup milk", "1.2.3 g salt", "2-3,000 g rice", "1" * 5000 + " g flour",
        "1 1/0 cup milk", "1 / 2 cup milk", "1⁄2 cup milk", "1/2/3 cup milk",
        "2 to 3% milk", "1 to 1,000 g rice",
        "7-grain bread", "1-inch piece ginger", "1 1/2-inch piece ginger", "2-3-inch piece ginger",
        "1 and 1/2-inch piece ginger", "80/20 ground beef", "2nd cut brisket",
        "200g-300ml milk", "1 cup + 2 tbsp milk", "1 cup and 2 tbsp milk", "1 cup/240 ml milk",
        "2 large or 3 small eggs", "2 eggs, or 3 small eggs", "1 fl oz – 2 fl oz rum",
        "2-3-4 eggs", "2…3 eggs", "1–1/2 cups milk", "1 or 1/0 cup milk",
    ],
)
def test_scaled_leaves_unreadable_quantities_unchanged(ingredient):
    r = _scaled(_create(ingredient), "2")
    assert r.status_code == 200
    assert r.json()["ingredients"] == [ingredient]


@pytest.mark.parametrize("filler", [" ", "a", "- ", "to ", "es", ", "])
def test_scaled_long_ingredient_is_fast(filler):
    start = time.perf_counter()
    assert _scaled(_create("2" + filler * 20000), "2").status_code == 200
    assert time.perf_counter() - start < 2


def test_scaled_is_in_openapi_schema():
    assert "/recipes/{recipe_id}/scaled" in client.get("/openapi.json").json()["paths"]


def test_scaled_recipe_without_ingredients():
    assert _scaled(_create(), "2").json()["ingredients"] == []


@pytest.mark.parametrize(
    "factor",
    ["", "abc", "1_0", "0", "-1", "nan", "inf", "1001", "1e999999999", "1e-999999999", "0.0000001"],
)
def test_scaled_invalid_factor_422(factor):
    assert _scaled(_create("200 g flour"), factor).status_code == 422


def test_scaled_missing_factor_422():
    assert client.get(f"/recipes/{_create('2 eggs')}/scaled").status_code == 422


@pytest.mark.parametrize("rid", [-1, 10**30])
def test_scaled_unknown_recipe_404(rid):
    r = _scaled(rid, "2")
    assert r.status_code == 404
    assert r.json() == {"detail": "unknown recipe"}


def test_unknown_recipe_404():
    r = client.get("/recipes/99999")
    assert r.status_code == 404
