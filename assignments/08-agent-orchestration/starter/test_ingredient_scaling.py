"""Tests for Task 3 — GET /recipes/{id}/scaled?factor=<n>.

Every test creates its own recipe and only inspects that recipe, so tests stay
independent of each other and of whatever rows already exist in the shared DB.
"""
import pytest
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def _create(ingredients: list[str], title: str = "Scalable", tags: list[str] | None = None) -> int:
    r = client.post(
        "/recipes", json={"title": title, "ingredients": ingredients, "tags": tags or []}
    )
    assert r.status_code == 200
    return r.json()["id"]


def _scaled(rid: int, factor) -> list[str]:
    r = client.get(f"/recipes/{rid}/scaled", params={"factor": factor})
    assert r.status_code == 200, r.text
    return r.json()["ingredients"]


def test_scales_integer_quantity_with_unit():
    rid = _create(["200 g flour", "2 eggs", "500 ml milk"])
    assert _scaled(rid, 2) == ["400 g flour", "4 eggs", "1000 ml milk"]


def test_response_keeps_other_recipe_fields_and_reports_factor():
    rid = _create(["100 g sugar"], title="Cookies", tags=["dessert"])
    r = client.get(f"/recipes/{rid}/scaled", params={"factor": 3})
    assert r.status_code == 200
    assert r.json() == {
        "id": rid,
        "title": "Cookies",
        "ingredients": ["300 g sugar"],
        "tags": ["dessert"],
        "factor": 3.0,
    }


@pytest.mark.parametrize(
    "factor, expected",
    [
        (0.5, ["100 g flour", "1 egg"]),
        (1.5, ["300 g flour", "3 egg"]),
        (1, ["200 g flour", "2 egg"]),
    ],
)
def test_fractional_and_identity_factors(factor, expected):
    rid = _create(["200 g flour", "2 egg"])
    assert _scaled(rid, factor) == expected


def test_decimal_quantities():
    rid = _create(["1.5 cups water", "0.25 tsp salt", ".5 l stock"])
    assert _scaled(rid, 2) == ["3 cups water", "0.5 tsp salt", "1 l stock"]


def test_results_are_rounded_without_trailing_zeros():
    rid = _create(["1 cup rice", "100 g butter"])
    assert _scaled(rid, 1 / 3) == ["0.333 cup rice", "33.333 g butter"]


def test_fractions_and_mixed_numbers():
    rid = _create(["1/2 cup sugar", "1 1/2 cups flour"])
    assert _scaled(rid, 2) == ["1 cup sugar", "3 cups flour"]


def test_quantity_attached_to_unit():
    rid = _create(["200g flour"])
    assert _scaled(rid, 2) == ["400g flour"]


def test_ingredients_without_numeric_quantity_are_unchanged():
    items = ["salt to taste", "a pinch of pepper", "flour", "", "Vitamin B12 tablet"]
    rid = _create(items)
    assert _scaled(rid, 2) == items


def test_only_leading_quantity_is_scaled():
    rid = _create(["2 eggs, beaten for 10 minutes"])
    assert _scaled(rid, 2) == ["4 eggs, beaten for 10 minutes"]


@pytest.mark.parametrize("item", ["1,5 kg potatoes", "1-2 cloves garlic", "1/0 cup x", "1.5.2 g y"])
def test_ambiguous_quantities_are_left_unchanged(item):
    rid = _create([item])
    assert _scaled(rid, 2) == [item]


def test_recipe_without_ingredients():
    rid = _create([])
    assert _scaled(rid, 2) == []


def test_scaling_does_not_modify_stored_recipe():
    original = ["200 g flour", "salt to taste"]
    rid = _create(original)
    assert _scaled(rid, 4) == ["800 g flour", "salt to taste"]
    # Stored recipe is untouched and repeated scaling is not cumulative.
    assert client.get(f"/recipes/{rid}").json()["ingredients"] == original
    assert _scaled(rid, 4) == ["800 g flour", "salt to taste"]


def test_unknown_recipe_returns_404():
    r = client.get("/recipes/99999999/scaled", params={"factor": 2})
    assert r.status_code == 404


def test_missing_factor_is_422():
    rid = _create(["200 g flour"])
    r = client.get(f"/recipes/{rid}/scaled")
    assert r.status_code == 422


@pytest.mark.parametrize("factor", ["0", "-1", "abc", "", "nan", "inf", "-inf", "1001"])
def test_invalid_factor_is_422(factor):
    rid = _create(["200 g flour"])
    r = client.get(f"/recipes/{rid}/scaled", params={"factor": factor})
    assert r.status_code == 422


def test_invalid_factor_checked_before_existence():
    # Invalid input is rejected even when the recipe does not exist.
    r = client.get("/recipes/99999999/scaled", params={"factor": 0})
    assert r.status_code == 422


def test_existing_get_recipe_unaffected():
    rid = _create(["200 g flour"])
    r = client.get(f"/recipes/{rid}")
    assert r.status_code == 200
    assert r.json()["ingredients"] == ["200 g flour"]
    assert "factor" not in r.json()


# --- Revision Round 1 regressions ---------------------------------------------


@pytest.mark.parametrize(
    "item", ["2 1/2-3 cups flour", "1 1/2/4 cup milk", "1 1/2.5 cups water", "2 1/2, sifted"]
)
def test_malformed_mixed_number_is_not_partially_scaled(item):
    # Previously the regex backtracked to the whole-number part and scaled only
    # that, e.g. "2 1/2-3 cups" -> "4 1/2-3 cups".
    rid = _create([item])
    assert _scaled(rid, 2) == [item]


def test_unrepresentably_large_quantities_are_returned_unchanged():
    # Previously these raised OverflowError and the endpoint returned 500.
    huge_int = "9" * 400 + " g flour"          # float() -> inf
    huge_fraction = "9" * 400 + "/1 g sugar"   # int / int -> OverflowError
    overflow_on_scale = "1" * 307 + " g salt"  # ~1.1e306: finite, but * 1000 -> inf
    rid = _create([huge_int, huge_fraction, overflow_on_scale, "200 g butter"])
    r = client.get(f"/recipes/{rid}/scaled", params={"factor": 1000})
    assert r.status_code == 200
    assert r.json()["ingredients"] == [
        huge_int,
        huge_fraction,
        overflow_on_scale,
        "200000 g butter",
    ]


def test_factor_at_upper_limit_is_accepted():
    rid = _create(["2 g saffron"])
    r = client.get(f"/recipes/{rid}/scaled", params={"factor": 1000})
    assert r.status_code == 200
    assert r.json()["ingredients"] == ["2000 g saffron"]
    assert r.json()["factor"] == 1000.0


def test_leading_whitespace_is_preserved():
    rid = _create(["  200 g flour", "\t1/2 cup milk"])
    assert _scaled(rid, 2) == ["  400 g flour", "\t1 cup milk"]


def test_very_small_results_use_positional_notation():
    rid = _create(["0.001 g yeast", "1 g salt"])
    assert _scaled(rid, 0.001) == ["0.000001 g yeast", "0.001 g salt"]
