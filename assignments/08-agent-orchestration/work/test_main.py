import uuid

from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_create_and_get_recipe():
    r = client.post(
        "/recipes",
        json={
            "title": "Pancakes",
            "ingredients": ["flour", "milk"],
            "tags": ["breakfast"],
        },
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


def test_unknown_recipe_404():
    r = client.get("/recipes/99999")
    assert r.status_code == 404


def _tagged(tag_suffix: str):
    """Create two recipes with unique tags; return (breakfast_id, dinner_id)."""
    a = client.post(
        "/recipes",
        json={"title": f"Omelette {tag_suffix}", "tags": [f"breakfast-{tag_suffix}"]},
    ).json()["id"]
    b = client.post(
        "/recipes",
        json={"title": f"Stew {tag_suffix}", "tags": [f"dinner-{tag_suffix}"]},
    ).json()["id"]
    return a, b


def test_filter_by_tag_returns_only_matching():
    suffix = uuid.uuid4().hex
    a, _ = _tagged(suffix)
    r = client.get("/recipes", params={"tag": f"breakfast-{suffix}"})
    assert r.status_code == 200
    assert [rec["id"] for rec in r.json()] == [a]


def test_filter_by_tag_is_case_insensitive():
    suffix = uuid.uuid4().hex
    a, _ = _tagged(suffix)
    r = client.get("/recipes", params={"tag": f"BREAKFAST-{suffix.upper()}"})
    assert r.status_code == 200
    assert [rec["id"] for rec in r.json()] == [a]


def test_filter_by_unknown_tag_returns_empty():
    r = client.get("/recipes", params={"tag": f"nosuchtag-{uuid.uuid4().hex}"})
    assert r.status_code == 200
    assert r.json() == []


def test_no_or_blank_tag_returns_all_in_id_order():
    suffix = uuid.uuid4().hex
    a, b = _tagged(suffix)
    for params in ({}, {"tag": ""}, {"tag": "   "}):
        r = client.get("/recipes", params=params)
        assert r.status_code == 200
        ids = [rec["id"] for rec in r.json()]
        assert a in ids and b in ids
        assert ids == sorted(ids)


def _make_recipe(title, ingredients):
    r = client.post("/recipes", json={"title": title, "ingredients": ingredients})
    assert r.status_code == 200
    return r.json()["id"]


def test_shopping_list_merges_and_dedups():
    a = _make_recipe("SL Pancakes", ["flour", "milk", "eggs"])
    b = _make_recipe("SL Crepes", ["milk", "butter", "flour"])
    r = client.get(f"/shopping-list?ids={a},{b}")
    assert r.status_code == 200
    assert r.json() == {
        "recipe_ids": [a, b],
        "items": ["flour", "milk", "eggs", "butter"],
    }


def test_shopping_list_case_and_whitespace_dedup():
    a = _make_recipe("SL Soup", ["Salt", "  onion "])
    b = _make_recipe("SL Stew", ["salt ", "ONION", "Carrot"])
    r = client.get(f"/shopping-list?ids={a},{b}")
    assert r.status_code == 200
    assert r.json()["items"] == ["Salt", "onion", "Carrot"]


def test_shopping_list_order_and_duplicate_ids():
    a = _make_recipe("SL A", ["apple", "banana"])
    b = _make_recipe("SL B", ["cherry", "apple"])
    r = client.get(f"/shopping-list?ids={b},{a},{b}")
    assert r.status_code == 200
    assert r.json() == {"recipe_ids": [b, a], "items": ["cherry", "apple", "banana"]}


def test_shopping_list_unknown_id_404():
    a = _make_recipe("SL Known", ["rice"])
    r = client.get(f"/shopping-list?ids={a},99999999")
    assert r.status_code == 404
    assert "99999999" in r.json()["detail"]


def test_shopping_list_malformed_ids_422():
    for query in ["ids=1,abc", "ids=", "ids=1,,2"]:
        r = client.get(f"/shopping-list?{query}")
        assert r.status_code == 422, query
    assert client.get("/shopping-list").status_code == 422


def test_scaled_multiplies_leading_quantities():
    rid = _make_recipe("Scale Bread", ["200 g flour", "3 eggs", "salt to taste"])
    r = client.get(f"/recipes/{rid}/scaled", params={"factor": 2})
    assert r.status_code == 200
    body = r.json()
    assert body["id"] == rid
    assert body["title"] == "Scale Bread"
    assert body["ingredients"] == ["400 g flour", "6 eggs", "salt to taste"]


def test_scaled_handles_decimals_fractions_mixed_and_ranges():
    rid = _make_recipe(
        "Scale Cake",
        ["1.5 cups milk", "1/2 tsp salt", "1 1/2 cups sugar", "2-3 eggs"],
    )
    r = client.get(f"/recipes/{rid}/scaled", params={"factor": 3})
    assert r.status_code == 200
    assert r.json()["ingredients"] == [
        "4.5 cups milk",
        "1.5 tsp salt",
        "4.5 cups sugar",
        "6-9 eggs",
    ]


def test_scaled_numbers_are_readable():
    rid = _make_recipe("Scale Soup", ["0.1 l stock", "200 g carrots", "1/3 cup oil"])
    r = client.get(f"/recipes/{rid}/scaled", params={"factor": 3})
    assert r.status_code == 200
    assert r.json()["ingredients"] == ["0.3 l stock", "600 g carrots", "1 cup oil"]
    r = client.get(f"/recipes/{rid}/scaled", params={"factor": 0.5})
    assert r.json()["ingredients"] == ["0.05 l stock", "100 g carrots", "0.17 cup oil"]


def test_scaled_odd_text_does_not_crash():
    odd = ["", "a pinch of salt", "1/0 cup water", "1.2.3 things", "12oz beef"]
    rid = _make_recipe("Scale Odd", odd)
    r = client.get(f"/recipes/{rid}/scaled", params={"factor": 2})
    assert r.status_code == 200
    assert r.json()["ingredients"] == [
        "",
        "a pinch of salt",
        "1/0 cup water",
        "1.2.3 things",
        "24oz beef",
    ]


def test_scaled_does_not_modify_stored_recipe():
    rid = _make_recipe("Scale Stored", ["200 g flour"])
    client.get(f"/recipes/{rid}/scaled", params={"factor": 2})
    assert client.get(f"/recipes/{rid}").json()["ingredients"] == ["200 g flour"]


def test_scaled_unknown_recipe_404():
    r = client.get("/recipes/99999999/scaled", params={"factor": 2})
    assert r.status_code == 404


def test_scaled_invalid_factor_422():
    rid = _make_recipe("Scale Invalid", ["200 g flour"])
    for factor in ["0", "-1", "abc", "nan", "inf"]:
        r = client.get(f"/recipes/{rid}/scaled", params={"factor": factor})
        assert r.status_code == 422, factor
    assert client.get(f"/recipes/{rid}/scaled").status_code == 422


def test_scaled_dash_and_to_ranges_scale_both_ends():
    rid = _make_recipe("Scale Ranges", ["2–3 eggs", "2—3 eggs", "2 to 3 eggs"])
    r = client.get(f"/recipes/{rid}/scaled", params={"factor": 2})
    assert r.status_code == 200
    assert r.json()["ingredients"] == ["4–6 eggs", "4—6 eggs", "4 to 6 eggs"]


def test_scaled_never_scales_part_of_a_number():
    odd = ["2,5 kg potatoes", "2-3,5 kg potatoes", "2 to 1/0 cups", "2 1/0 cups"]
    rid = _make_recipe("Scale Partial", odd)
    r = client.get(f"/recipes/{rid}/scaled", params={"factor": 2})
    assert r.status_code == 200
    assert r.json()["ingredients"] == odd


def test_scaled_small_amounts_never_zero_and_halves_round_up():
    rid = _make_recipe("Scale Small", ["0.001 g yeast", "1/8 tsp salt"])
    r = client.get(f"/recipes/{rid}/scaled", params={"factor": 1})
    assert r.status_code == 200
    assert r.json()["ingredients"] == ["0.001 g yeast", "0.13 tsp salt"]
    egg = _make_recipe("Scale Egg", ["1 egg"])
    r = client.get(f"/recipes/{egg}/scaled", params={"factor": 0.0001})
    assert r.status_code == 200
    assert r.json()["ingredients"] == ["0.0001 egg"]


def test_scaled_count_before_package_size_still_scales():
    rid = _make_recipe(
        "Scale Packages",
        ["2 400 g tins chopped tomatoes", "3 2-inch pieces ginger", "1 15oz can"],
    )
    r = client.get(f"/recipes/{rid}/scaled", params={"factor": 2})
    assert r.status_code == 200
    assert r.json()["ingredients"] == [
        "4 400 g tins chopped tomatoes",
        "6 2-inch pieces ginger",
        "2 15oz can",
    ]


def test_scaled_thousands_separator_is_one_number():
    rid = _make_recipe("Scale Thousands", ["1,000 g flour", "1,000-2,000 ml water"])
    r = client.get(f"/recipes/{rid}/scaled", params={"factor": 2})
    assert r.status_code == 200
    assert r.json()["ingredients"] == ["2000 g flour", "2000-4000 ml water"]


def test_scaled_large_factor_does_not_crash():
    rid = _make_recipe("Scale Large", ["1 egg"])
    r = client.get(f"/recipes/{rid}/scaled", params={"factor": 1e26})
    assert r.status_code == 200
    assert r.json()["ingredients"] == ["100000000000000000000000000 egg"]


def test_scaled_range_without_space_after_to_is_unchanged():
    rid = _make_recipe("Scale To", ["2 to3 eggs"])
    r = client.get(f"/recipes/{rid}/scaled", params={"factor": 2})
    assert r.json()["ingredients"] == ["2 to3 eggs"]
