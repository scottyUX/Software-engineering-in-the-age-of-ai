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


def test_list_recipes():
    client.post("/recipes", json={"title": "Toast"})
    r = client.get("/recipes")
    assert r.status_code == 200
    assert any(rec["title"] == "Toast" for rec in r.json())


def test_list_recipes_by_tag_case_insensitive():
    client.post(
        "/recipes",
        json={"title": "Tag Filter Breakfast", "ingredients": [], "tags": ["Breakfast"]},
    )
    client.post(
        "/recipes",
        json={"title": "Tag Filter Lunch", "ingredients": [], "tags": ["Lunch"]},
    )

    r = client.get("/recipes", params={"tag": "breakFAST"})

    assert r.status_code == 200
    assert r.json()
    assert all("breakfast" in [tag.casefold() for tag in rec["tags"]] for rec in r.json())
    assert any(rec["title"] == "Tag Filter Breakfast" for rec in r.json())


def test_list_recipes_without_tag_keeps_all_recipes():
    r = client.get("/recipes")

    assert r.status_code == 200
    assert isinstance(r.json(), list)


def test_unknown_recipe_404():
    r = client.get("/recipes/99999")
    assert r.status_code == 404


def test_scale_recipe_ingredients():
    recipe = client.post(
        "/recipes",
        json={
            "title": "Scaling Test",
            "ingredients": ["200 g flour", "1.5 cups milk", "2 eggs", "salt"],
            "tags": ["test"],
        },
    ).json()

    r = client.get(f"/recipes/{recipe['id']}/scaled", params={"factor": 2})

    assert r.status_code == 200
    assert r.json() == {
        **recipe,
        "ingredients": ["400 g flour", "3 cups milk", "4 eggs", "salt"],
    }


def test_scale_unknown_recipe_404():
    r = client.get("/recipes/99999/scaled", params={"factor": 2})
    assert r.status_code == 404


@pytest.mark.parametrize("factor", ["0", "-1", "NaN", "Infinity", "-Infinity"])
def test_scale_rejects_non_positive_or_non_finite_factors(factor):
    recipe = client.post("/recipes", json={"title": "Invalid Factor"}).json()

    r = client.get(f"/recipes/{recipe['id']}/scaled", params={"factor": factor})

    assert r.status_code == 422


def test_scale_supports_fractions_mixed_numbers_and_multiple_quantities():
    recipe = client.post(
        "/recipes",
        json={
            "title": "Fraction Scaling",
            "ingredients": [
                "1/2 cup milk",
                "1 1/2 tsp salt",
                "2 cans tomatoes, 1 can broth",
            ],
        },
    ).json()

    r = client.get(f"/recipes/{recipe['id']}/scaled", params={"factor": 2})

    assert r.status_code == 200
    assert r.json()["ingredients"] == [
        "1 cup milk",
        "3 tsp salt",
        "4 cans tomatoes, 2 can broth",
    ]


def test_scale_formats_whole_and_decimal_quantities_without_artifacts():
    recipe = client.post(
        "/recipes",
        json={
            "title": "Quantity Formatting",
            "ingredients": [
                "100.0 g flour",
                "0.1 L water",
                "0.1 kg sugar",
                "1/2 cup cream",
            ],
        },
    ).json()

    r = client.get(f"/recipes/{recipe['id']}/scaled", params={"factor": 2})

    assert r.status_code == 200
    assert r.json()["ingredients"] == [
        "200 g flour",
        "0.2 L water",
        "0.2 kg sugar",
        "1 cup cream",
    ]

    third = client.get(f"/recipes/{recipe['id']}/scaled", params={"factor": 3})
    assert third.json()["ingredients"][2] == "0.3 kg sugar"


def test_scale_calls_do_not_mutate_stored_recipe():
    recipe = client.post(
        "/recipes",
        json={
            "title": "Repeated Scaling",
            "ingredients": ["1/2 cup milk", "2 eggs"],
        },
    ).json()

    doubled = client.get(
        f"/recipes/{recipe['id']}/scaled", params={"factor": 2}
    )
    halved = client.get(
        f"/recipes/{recipe['id']}/scaled", params={"factor": 0.5}
    )
    stored = client.get(f"/recipes/{recipe['id']}")

    assert doubled.json()["ingredients"] == ["1 cup milk", "4 eggs"]
    assert halved.json()["ingredients"] == ["0.25 cup milk", "1 eggs"]
    assert stored.json()["ingredients"] == ["1/2 cup milk", "2 eggs"]


def test_scale_invalid_recipe_id_returns_422():
    r = client.get("/recipes/not-an-id/scaled", params={"factor": 2})
    assert r.status_code == 422


def test_shopping_list_merges_and_deduplicates_ingredients():
    first = client.post(
        "/recipes",
        json={
            "title": "Shopping One",
            "ingredients": ["flour", "milk", "egg"],
        },
    ).json()["id"]
    second = client.post(
        "/recipes",
        json={
            "title": "Shopping Two",
            "ingredients": ["milk", "sugar", "flour"],
        },
    ).json()["id"]

    r = client.get(f"/shopping-list?ids={first},{second}")

    assert r.status_code == 200
    assert r.json() == ["flour", "milk", "egg", "sugar"]


def test_shopping_list_handles_missing_invalid_and_unknown_ids():
    r = client.get("/shopping-list")
    assert r.status_code == 200
    assert r.json() == []

    r = client.get("/shopping-list?ids=bad,,99999,-1")
    assert r.status_code == 200
    assert r.json() == []
