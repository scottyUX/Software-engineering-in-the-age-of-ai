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
        ("1/3 cup oil", "1", "0.333 cup oil"),
        ("1/3 cup oil", "4", "1.333 cup oil"),
        ("2-3 eggs", "2", "4-6 eggs"),
        ("2 to 3 eggs", "2", "4 to 6 eggs"),
        ("2 - 3 eggs", "2", "4 - 6 eggs"),
        ("1/2-3/4 cup milk", "2", "1-1.5 cup milk"),
        ("1-1 1/2 cups milk", "2", "2-3 cups milk"),
        ("2 or 3 eggs", "2", "4 or 6 eggs"),
        ("2–3 eggs", "2", "4–6 eggs"),
        ("2 To 3 eggs", "2", "4 To 6 eggs"),
        ("1.25 cups milk", "0.333333", "0.417 cups milk"),  # always rounded
        ("1/8 tsp salt", "0.333333", "0.0417 tsp salt"),
        ("1.123456789 g salt", "1.123456", "1.262 g salt"),
        ("0.123456789 g salt", "1", "0.123 g salt"),
        ("0.9999 g salt", "1", "1 g salt"),
        ("0 g salt", "2", "0 g salt"),
        ("3 eggs", "0.3333333333333333", "1 eggs"),
        ("200 g all-purpose flour", "2", "400 g all-purpose flour"),
        ("2 tomatoes", "2", "4 tomatoes"),
        ("2 tbsp butter, plus more for greasing", "2", "4 tbsp butter, plus more for greasing"),
        ("2", "1.5", "3"),
        ("½ cup milk", "2", "1 cup milk"),
        ("½cup milk", "3", "1.5cup milk"),
        ("1½ cups milk", "2", "3 cups milk"),
        ("1 ½ cups milk", "2", "3 cups milk"),
        ("12¼ cups milk", "2", "24.5 cups milk"),
        ("⅓ cup oil", "3", "1 cup oil"),
        ("⅞ cup oil", "2", "1.75 cup oil"),
        ("⅒ cup oil", "10", "1 cup oil"),
        ("½-¾ cup milk", "2", "1-1.5 cup milk"),
        ("1 to 1½ cups milk", "2", "2 to 3 cups milk"),
        # Words that only look like a second amount.
        ("2 cups half and half", "2", "4 cups half and half"),
        ("2 cups half & half", "2", "4 cups half & half"),
        ("2 tsp five-spice powder", "2", "4 tsp five-spice powder"),
        ("2 tsp salt and pepper", "2", "4 tsp salt and pepper"),
        ("2 oranges", "2", "4 oranges"),
        ("2 tbsp half-fat yogurt", "2", "4 tbsp half-fat yogurt"),
        ("3 Grade A eggs", "2", "6 Grade A eggs"),
        ("2 or more eggs", "2", "4 or more eggs"),
        ("2 dozen eggs", "2", "4 dozen eggs"),
        ("1 pork tenderloin", "2", "2 pork tenderloin"),
        ("2 twelve-oz cans beans", "2", "4 twelve-oz cans beans"),
        ("2 carrots and parsnips", "2", "4 carrots and parsnips"),
        # Percentages and descriptions hold numbers that aren't a second amount.
        ("2 cups 2% milk", "2", "4 cups 2% milk"),
        ("100 g 70% dark chocolate", "2", "200 g 70% dark chocolate"),
        ("100 g 70-85% dark chocolate", "2", "200 g 70-85% dark chocolate"),
        ("2 cups milk, 2%", "2", "4 cups milk, 2%"),
        ("1 onion, cut in half", "2", "2 onion, cut in half"),
        ("1 onion, cut into 2 cm pieces", "2", "2 onion, cut into 2 cm pieces"),
        ("200 g flour, sifted in a bowl", "2", "400 g flour, sifted in a bowl"),
        ("3 eggs, one at a time", "2", "6 eggs, one at a time"),
        ("2 tbsp oil for a pan", "2", "4 tbsp oil for a pan"),
        ("2 cups less-sodium broth", "2", "4 cups less-sodium broth"),
        # A unit word inside the food name, right after the real unit.
        ("10 oz pound cake", "2", "20 oz pound cake"),
        ("1 cup pound cake crumbs", "2", "2 cup pound cake crumbs"),
        ("2 fl oz rum", "2", "4 fl oz rum"),
        ("2 cups lemon verbena", "2", "4 cups lemon verbena"),
        ("2 cups nonplussed greens", "2", "4 cups nonplussed greens"),
        ("2 tbsp oil plus a little more to fry", "2", "4 tbsp oil plus a little more to fry"),
        ("2 tbsp oil plus additional to fry", "2", "4 tbsp oil plus additional to fry"),
        ("2 tbsp butter, plus extra", "2", "4 tbsp butter, plus extra"),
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
        # Compound amounts must never be half-scaled.
        "2 lb 4 oz beef", "1 cup 2 tbsp milk", "1 tbsp 1 tsp oil", "1 cup plus two tbsp milk",
        "2 and a half cups milk", "2 and half cups milk", "2 cups ½ tbsp milk",
        "1 cup minus a tbsp milk", "1 cup (240 ml) milk", "2 400 g cans tomatoes",
        "1 14-oz can tomatoes", "2 x 400 g cans",
        "2 lb, 4 oz beef", "200 g flour, about 1 cup", "2 lb, four oz beef",
        "1 cup 2% milk plus 2 tbsp cream", "1 cup 2% milk and 3 tbsp cream",
        # Second unit after the first, whatever words come between.
        "1 kg hundred grams flour", "1 lb couple oz beef", "1 lb couple of oz beef",
        "1 kg two hundred grams flour", "1 tsp salt and pinch pepper",
        # Joiner without an article or number.
        "1 cup less tablespoon milk", "1 cup and pinch salt", "1 cup and fifth milk",
        "1 cup milk less tablespoon", "2 eggs and couple yolks", "2 large eggs and one yolk",
        "2 large eggs and pinch salt",
        # "Plus extra" followed by a real second amount.
        "1 cup plus additional tbsp milk", "2 eggs plus extra yolk", "2 eggs, plus extra yolk",
        "1 cup plus a little more than a tbsp milk",
        # Second amount in words, after the first unit.
        "1 lb twelve oz beef", "2 pounds eleven ounces beef", "1 cup less a tbsp milk",
        "1 pound half an ounce beef", "1 tsp and a pinch salt", "1 tablespoon one teaspoon oil",
        "1 kg fifty grams flour", "1 l fifty ml milk", "1 litre one deciliter milk",
        "1 quart one pint stock", "1 gallon one quart stock", "1 lbs one tbsps oil",
        # Joiner right after the quantity.
        "2 and quarter cups milk", "2 and-a-half cups milk", "2 AND a half cups milk",
        "2 plus half cups milk", "2 less a spoonful", "2 minus a spoonful", "2 to three eggs",
        "2 or three eggs", "2 & a half cups milk", "2 + half cups milk",
        # "Plus" or "minus" with a real second amount.
        "1 cup plus quarter cup milk", "1 cup plus another tbsp milk", "2 eggs plus one yolk",
        "2 eggs, plus a yolk", "2 eggs + one yolk", "2 eggs minus a yolk",
        "2 eggs plus two extra yolks", "4 tbsp butter, plus an extra tbsp for greasing",
        "2 tbsp butter, plus an extra pat",
        # Joiner after the unit or item.
        "1 cup and a half milk", "1 lb and a half beef", "1 cup AND A HALF milk",
        "1 cup and-a-half milk", "1 cup and half milk", "1 cup and two-thirds milk",
        "1 cup and half-cup milk", "1 cup and about a tbsp milk", "2 eggs and one yolk",
        "2 eggs and a yolk", "2 eggs less one white", "2 eggs or an extra yolk",
        # Other amounts in words.
        "1 stick two tbsp butter", "2 eggs two yolks", "1 lb sixteen grams beef",
        "1 lb twenty-one grams beef", "2 cups half and half a cup sugar",
        "1 cup (about a handful) spinach",
        # Forms that aren't supported.
        "1-½ cups milk", "½½ cup milk", "½-inch piece ginger", "½% milk", "1½ ½ cups milk",
        "1-1/2 cups milk", "1 and 1/2 cups milk", "200g-300g flour", "200 g - 300 g flour",
        "1 cup or 2 cups milk", "2to3 eggs", "2 omega-3 eggs",
    ],
)
def test_scaled_leaves_unreadable_quantities_unchanged(ingredient):
    r = _scaled(_create(ingredient), "2")
    assert r.status_code == 200
    assert r.json()["ingredients"] == [ingredient]


def test_scaled_recipe_without_ingredients():
    assert _scaled(_create(), "2").json()["ingredients"] == []


@pytest.mark.parametrize(
    "factor",
    [
        "", "abc", "1_0", "0", "-1", "nan", "inf", "1001", "1e999999999", "1e-999999999", "0.0000001",
        "1." + "1" * 21,  # too many decimal places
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
