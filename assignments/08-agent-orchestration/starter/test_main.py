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
        ("2", "1000", "2000"),
        ("  200 g flour ", "2", "  400 g flour "),
        ("0.1 l milk", "3", "0.3 l milk"),  # exact, no float noise
        (".5 tsp salt", "3", "1.5 tsp salt"),
        ("1/2 cup milk", "3", "1.5 cup milk"),
        ("80/20 g mix", "2", "8 g mix"),
        ("1 1/2 cups milk", "2", "3 cups milk"),
        # Fraction characters.
        ("½ cup milk", "2", "1 cup milk"),
        ("½cup milk", "3", "1.5cup milk"),
        ("¼ cup milk", "2", "0.5 cup milk"),
        ("¾ cup milk", "2", "1.5 cup milk"),
        ("⅓ cup oil", "3", "1 cup oil"),
        ("⅔ cup oil", "3", "2 cup oil"),
        ("1½ cups milk", "2", "3 cups milk"),
        ("1 ½ cups milk", "2", "3 cups milk"),
        # Ranges.
        ("2-3 eggs", "2", "4-6 eggs"),
        ("2 - 3 eggs", "2", "4 - 6 eggs"),
        ("2–3 eggs", "2", "4–6 eggs"),
        ("2 to 3 eggs", "2", "4 to 6 eggs"),
        ("1/2-3/4 cup milk", "2", "1-1.5 cup milk"),
        ("1-1 1/2 cups milk", "2", "2-3 cups milk"),
        ("1 to 1½ cups milk", "2", "2 to 3 cups milk"),
        # Rounding and formatting.
        ("1/3 cup oil", "4", "1.333 cup oil"),
        ("2/3 cup oil", "1", "0.667 cup oil"),
        ("0.9999 g salt", "1", "1 g salt"),
        ("0.0005 g salt", "1", "0.001 g salt"),
        ("1 g saffron", "0.0001", "0.001 g saffron"),  # not rounded to zero
        ("1 g saffron", "0." + "0" * 5000 + "1", "0.001 g saffron"),
        ("0 g salt", "2", "0 g salt"),
        ("1000000 g rice", "1000", "1000000000 g rice"),  # no exponent
        ("1" * 5000 + " g flour", "2", "2" * 5000 + " g flour"),
        # Words are never numbers, and hyphens inside later words don't matter.
        ("2 eggs and one yolk", "2", "4 eggs and one yolk"),
        ("2 to three eggs", "2", "4 to three eggs"),
        ("2 tomatoes", "2", "4 tomatoes"),
        ("200 g all-purpose flour", "2", "400 g all-purpose flour"),
    ],
)
def test_scaled_quantities(ingredient, factor, expected):
    r = _scaled(_create(ingredient), factor)
    assert r.status_code == 200
    assert r.json()["ingredients"] == [expected]


@pytest.mark.parametrize(
    "ingredient",
    [
        # No leading quantity.
        "", "salt", "flour (200 g)", "-2 eggs", "⅛ tsp salt", "1⅛ tsp salt",
        # Followed by "%", or by a hyphen and a letter.
        "2% milk", "2 % milk", "12% cream", "½% milk", "2 to 3% milk",
        "7-grain bread", "12-grain bread", "½-inch piece ginger", "1 1/2-inch piece ginger",
        "2-3-inch piece ginger",
        # Another number later in the text.
        "2 lb 4 oz beef", "2 cups 2% milk", "200g-300g flour", "1 cup (240 ml) milk",
        "2 or 3 eggs", "2 cups ½ tbsp milk", "½½ cup milk", "2-3-4 eggs", "1 cup or ⅔ cup milk",
        "2 cups ٣ milk",
        # Malformed numbers.
        "1,000 g flour", "1,5 kg rice", "1/2/3 cup milk", "1.2.3 g salt", "1 / 2 cup milk",
        "1 to 1,000 g rice", "1/0 cup milk", "1 1/0 cup milk", "1 to 1/0 cup milk",
    ],
)
def test_scaled_leaves_ingredient_unchanged(ingredient):
    r = _scaled(_create(ingredient), "2")
    assert r.status_code == 200
    assert r.json()["ingredients"] == [ingredient]


def test_scaled_recipe_without_ingredients():
    assert _scaled(_create(), "2").json()["ingredients"] == []


@pytest.mark.parametrize(
    "factor",
    [
        "", "abc", "1_0", "1/2", "1,5", "0", "0.0", "-1", "nan", "inf", "1000.001", "1" * 5000,
        "1e2", "1e999999999", "1e-999999999",
    ],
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
