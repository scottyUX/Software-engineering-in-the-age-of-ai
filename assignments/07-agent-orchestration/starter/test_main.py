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


def test_unknown_recipe_404():
    r = client.get("/recipes/99999")
    assert r.status_code == 404


def test_shopping_list_merges_and_deduplicates_preserving_order():
    r1 = client.post(
        "/recipes",
        json={"title": "Waffles", "ingredients": ["Flour", "milk", "eggs"]},
    ).json()["id"]
    r2 = client.post(
        "/recipes",
        json={"title": "Omelette", "ingredients": ["EGGS", "butter", "flour", "salt"]},
    ).json()["id"]

    res = client.get(f"/shopping-list?ids={r1},{r2}")
    assert res.status_code == 200
    assert res.json() == {"ingredients": ["Flour", "milk", "eggs", "butter", "salt"]}

    # Reversing IDs reverses the recipe traversal order and keeps first-seen casing
    res_rev = client.get(f"/shopping-list?ids={r2},{r1}")
    assert res_rev.status_code == 200
    assert res_rev.json() == {"ingredients": ["EGGS", "butter", "flour", "salt", "milk"]}


def test_shopping_list_empty_and_missing_ids():
    for query in ("", "?ids=", "?ids=%20%20", "?ids=,"):
        res = client.get(f"/shopping-list{query}")
        assert res.status_code == 200
        assert res.json() == {"ingredients": []}


def test_shopping_list_duplicate_ids_and_whitespace():
    r1 = client.post(
        "/recipes",
        json={"title": "Salad", "ingredients": ["lettuce", "tomato"]},
    ).json()["id"]
    r2 = client.post(
        "/recipes",
        json={"title": "Empty", "ingredients": []},
    ).json()["id"]

    res = client.get(f"/shopping-list?ids= {r1} , {r1} , {r2},")
    assert res.status_code == 200
    assert res.json() == {"ingredients": ["lettuce", "tomato"]}


def test_shopping_list_invalid_ids_400():
    for bad_ids in ("abc", "1,foo", "0", "-3"):
        res = client.get(f"/shopping-list?ids={bad_ids}")
        assert res.status_code == 400


def test_shopping_list_unknown_recipe_404():
    r1 = client.post(
        "/recipes",
        json={"title": "Soup", "ingredients": ["water"]},
    ).json()["id"]

    res = client.get(f"/shopping-list?ids={r1},999999")
    assert res.status_code == 404


def test_filter_recipes_by_tag():
    r1 = client.post(
        "/recipes",
        json={"title": "Oatmeal", "ingredients": ["oats"], "tags": ["tag-filter-breakfast"]},
    )
    r2 = client.post(
        "/recipes",
        json={"title": "Smoothie", "ingredients": ["berry"], "tags": ["quick", "tag-filter-breakfast"]},
    )
    r3 = client.post(
        "/recipes",
        json={"title": "Soup", "ingredients": ["tomato"], "tags": ["fast"]},
    )
    r4 = client.post(
        "/recipes",
        json={"title": "Plain Rice", "ingredients": ["rice"], "tags": []},
    )
    id1, id2, id3, id4 = r1.json()["id"], r2.json()["id"], r3.json()["id"], r4.json()["id"]

    res = client.get("/recipes", params={"tag": "tag-filter-breakfast"})
    assert res.status_code == 200
    data = res.json()
    returned_ids = [rec["id"] for rec in data]
    assert id1 in returned_ids
    assert id2 in returned_ids
    assert id3 not in returned_ids
    assert id4 not in returned_ids
    assert returned_ids == sorted(returned_ids)
    assert all("tag-filter-breakfast" in rec["tags"] for rec in data)


def test_filter_recipes_exact_tag_no_substring_match():
    r_sub = client.post(
        "/recipes",
        json={"title": "Quick Salad", "tags": ["superfast"]},
    )
    r_exact = client.post(
        "/recipes",
        json={"title": "Fast Salad", "tags": ["fast"]},
    )
    res = client.get("/recipes", params={"tag": "fast"})
    assert res.status_code == 200
    returned_ids = [rec["id"] for rec in res.json()]
    assert r_exact.json()["id"] in returned_ids
    assert r_sub.json()["id"] not in returned_ids


def test_filter_recipes_nonexistent_tag():
    res = client.get("/recipes", params={"tag": "nonexistent-tag-99999"})
    assert res.status_code == 200
    assert res.json() == []


def test_list_recipes_without_tag_returns_all():
    r1 = client.post("/recipes", json={"title": "Tacos", "tags": ["dinner"]})
    r2 = client.post("/recipes", json={"title": "Water", "tags": []})
    res = client.get("/recipes")
    assert res.status_code == 200
    returned_ids = [rec["id"] for rec in res.json()]
    assert r1.json()["id"] in returned_ids
    assert r2.json()["id"] in returned_ids
    assert returned_ids == sorted(returned_ids)


def test_filter_recipes_empty_tag():
    r = client.post("/recipes", json={"title": "Stew", "tags": ["dinner"]})
    res = client.get("/recipes", params={"tag": ""})
    assert res.status_code == 200
    returned_ids = [rec["id"] for rec in res.json()]
    assert r.json()["id"] not in returned_ids
