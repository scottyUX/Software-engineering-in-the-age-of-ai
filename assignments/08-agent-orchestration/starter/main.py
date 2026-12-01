"""Recipe Box — starter app for Week 8.

A tiny FastAPI service for recipes and tags, with a static frontend. Use it as the
playground for concurrent multi-agent work and a generator-critic loop.

Run:
    pip install -r requirements.txt
    uvicorn main:app --reload
    # open http://localhost:8000/
Test:
    pytest
"""
import json
import re
import sqlite3
from contextlib import closing
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel, BeforeValidator

BASE = Path(__file__).parent
DB_PATH = BASE / "recipes.db"

app = FastAPI(title="Recipe Box")


def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with closing(get_db()) as conn:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS recipes (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                title       TEXT NOT NULL,
                ingredients TEXT NOT NULL,  -- JSON list of strings
                tags        TEXT NOT NULL   -- JSON list of strings
            )"""
        )
        conn.commit()


init_db()


class RecipeIn(BaseModel):
    title: str
    ingredients: list[str] = []
    tags: list[str] = []


def _row_to_recipe(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "title": row["title"],
        "ingredients": json.loads(row["ingredients"]),
        "tags": json.loads(row["tags"]),
    }


@app.get("/")
def index():
    return FileResponse(BASE / "static" / "index.html")


@app.post("/recipes")
def create_recipe(recipe: RecipeIn):
    with closing(get_db()) as conn:
        cur = conn.execute(
            "INSERT INTO recipes (title, ingredients, tags) VALUES (?, ?, ?)",
            (recipe.title, json.dumps(recipe.ingredients), json.dumps(recipe.tags)),
        )
        conn.commit()
        rid = cur.lastrowid
    return {"id": rid, **recipe.model_dump()}


def _normalize_tag(tag: str) -> str:
    return tag.strip().casefold()


@app.get("/recipes")
def list_recipes(tag: str | None = None):
    wanted = None if tag is None else _normalize_tag(tag)
    if wanted == "":
        raise HTTPException(status_code=422, detail="tag must not be empty")
    with closing(get_db()) as conn:
        rows = conn.execute("SELECT * FROM recipes ORDER BY id").fetchall()
    recipes = [_row_to_recipe(r) for r in rows]
    if wanted is None:
        return recipes
    return [r for r in recipes if wanted in map(_normalize_tag, r["tags"])]


@app.get("/recipes/{recipe_id}")
def get_recipe(recipe_id: int):
    with closing(get_db()) as conn:
        row = conn.execute("SELECT * FROM recipes WHERE id = ?", (recipe_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="unknown recipe")
    return _row_to_recipe(row)


# "1 1/2", "1/2", "1.5" or "200". Digit counts are bounded so int() can't hit its size limit, and
# fractions have a one-digit numerator so that ratios ("80/20 ground beef") aren't read as one.
_QUANTITY = r"(?:(?:[0-9]{1,9} )?[0-9]/[1-9][0-9]?|[0-9]{0,9}\.[0-9]{1,9}|[0-9]{1,9})"
# <indent><quantity>[<separator><quantity>]<rest>, where rest starts with a word. That rules out
# "2% milk" and "1-inch piece"; "00 flour" and "2nd cut" aren't amounts either.
_INGREDIENT = re.compile(
    rf"(\s*)(?!0[0-9])({_QUANTITY})(?:(\s*[-–]\s*|\s+(?:to|or)\s+)({_QUANTITY}))?"
    r"(?!(?:st|nd|rd|th)\b)(\s*(?:[^\W\d_].*)?)",
    re.IGNORECASE | re.DOTALL,
)
# A second amount in words, as in "1 cup plus two tbsp" or "2 and a half cups".
_AMOUNT_IN_WORDS = re.compile(
    r"\b(?:one|two|three|four|five|six|seven|eight|nine|ten)\b|(?:and|plus|minus|[&+])\s+(?:an?|half)\b",
    re.IGNORECASE,
)


def _reject_underscores(value):
    if isinstance(value, str) and "_" in value:  # Decimal() would accept "1_0"
        raise ValueError("factor must be a decimal number")
    return value


def _parse_quantity(text: str) -> Fraction:
    return sum(map(Fraction, text.split()), Fraction(0))


def _format_quantity(value: Fraction) -> str:
    amount = Decimal(value.numerator) / Decimal(value.denominator)
    # Three decimals, or three significant digits below 1 so small amounts don't become 0.
    rounded = Decimal(f"{amount:.3f}" if amount >= 1 else f"{amount:.3g}")
    text = f"{rounded:f}"
    return text.rstrip("0").rstrip(".") if "." in text else text


def _scale_ingredient(ingredient: str, factor: Fraction) -> str:
    """Scale the leading quantity, or return the text unchanged if it isn't the only amount."""
    match = _INGREDIENT.fullmatch(ingredient)
    if match is None:
        return ingredient
    indent, low, separator, high, rest = match.groups()
    # Never scale half of "2 lb 4 oz beef" or "1 cup plus two tbsp milk".
    if any(char.isnumeric() for char in rest) or _AMOUNT_IN_WORDS.search(rest):
        return ingredient
    low = _parse_quantity(low)
    scaled = indent + _format_quantity(low * factor)
    if high:
        high = _parse_quantity(high)
        if high < low:  # not a range; "1-1/2 cups" may mean one and a half
            return ingredient
        scaled += separator + _format_quantity(high * factor)
    return scaled + rest


@app.get("/recipes/{recipe_id}/scaled")
def get_scaled_recipe(
    recipe_id: int,
    factor: Annotated[
        Decimal,
        BeforeValidator(_reject_underscores),
        Query(ge=0.000001, le=1000, decimal_places=20),
    ],
):
    if abs(recipe_id) >= 2**63:  # outside SQLite's integer range
        raise HTTPException(status_code=404, detail="unknown recipe")
    recipe = get_recipe(recipe_id)
    exact_factor = Fraction(factor)
    recipe["ingredients"] = [_scale_ingredient(i, exact_factor) for i in recipe["ingredients"]]
    return recipe


@app.get("/shopping-list")
def shopping_list(ids: str):
    try:
        if "_" in ids:  # int() would accept "1_0"
            raise ValueError
        wanted = list(dict.fromkeys(int(part) for part in ids.split(",")))
    except ValueError:
        raise HTTPException(status_code=422, detail="ids must be comma-separated integers")
    # json_each copes with any number of ids, and with ids beyond SQLite's 64-bit range.
    with closing(get_db()) as conn:
        rows = conn.execute(
            "SELECT * FROM recipes WHERE id IN (SELECT value FROM json_each(?))",
            (json.dumps(wanted),),
        ).fetchall()
    recipes = {row["id"]: _row_to_recipe(row) for row in rows}
    missing = [str(i) for i in wanted if i not in recipes]
    if missing:
        raise HTTPException(status_code=404, detail=f"unknown recipe ids: {', '.join(missing)}")
    merged: dict[str, str] = {}
    for i in wanted:
        for ingredient in recipes[i]["ingredients"]:
            name = ingredient.strip()
            merged.setdefault(name.casefold(), name)
    return {"ingredients": list(merged.values())}
