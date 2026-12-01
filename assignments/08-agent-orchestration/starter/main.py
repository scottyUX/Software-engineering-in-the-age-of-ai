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
import unicodedata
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


# A quantity is "200", "1.5", "1/2", "1 1/2" (or "1-1/2", "1 and 1/2"), "½" or "1½". Digit
# counts are bounded so that absurd input can't hit int()'s size limit. A bare fraction has a
# one-digit numerator, which leaves ratios such as "80/20 ground beef" alone.
_INT = r"[0-9]{1,9}"
_VULGAR = "[¼½¾⅐-⅞]"
_AND = r"(?:\s+and\s+|\s*&\s*)"
_QUANTITY = (
    rf"(?:{_INT}(?:[ -]+|{_AND}){_INT}/[1-9][0-9]{{0,8}}|[0-9]/[1-9][0-9]{{0,8}}"
    rf"|(?:{_INT}(?:[\s-]*|{_AND}))?{_VULGAR}|{_INT}\.[0-9]{{1,9}}|\.[0-9]{{1,9}}|{_INT})"
)
_LETTER = "[^\\W\\d_¼½¾⅐-⅞]"
_DASH = "[-‐-―−~]"
_RANGE = rf"\s*(?:{_DASH}|(?<!{_LETTER})(?:to|or))\s*"
# What makes a second amount follow the first. A hyphen between a letter and a digit doesn't
# count, because it is part of a name ("2 omega-3 eggs").
_JOINER = (
    rf"(?:(?<!{_LETTER})-\s*|-\s+|[‐-―−~/⁄+=&]\s*|(?<!{_LETTER})(?:to|or|and|plus)\s*)"
    rf"(?:\.?[0-9]|{_VULGAR})"
)
# A leading quantity or range: "2-3 eggs", or "200 g - 300 g flour" with the same unit on both
# ends. The lookahead rejects text we can't read in full or that isn't an amount, so those
# ingredients are left as they are.
_LEADING_QUANTITY = re.compile(
    rf"""(\s*)(?!0[0-9])({_QUANTITY})
    (?:
        ({_RANGE})({_QUANTITY})
        | (\s*({_LETTER}+?)(?:e?s)?\.?{_RANGE})({_QUANTITY})(?=\s*\6(?:e?s)?(?!{_LETTER}))
    )?
    (?!
        [0-9] | [.,…]+[0-9]                # 1,000 or 1.2.3
        | \s*% | \s*{_VULGAR} | \s+[0-9]+\s*[/⁄]
        | {_DASH}{_LETTER}                 # 7-grain, 1-inch
        | (?:st|nd|rd|th)\b
        | {_LETTER}+\.?{_DASH}\s*[.0-9]    # 200g-300ml
        | [^\d,;(]*(?:,\s*)?{_JOINER}      # 1 cup + 2 tbsp, 2 large or 3 small eggs
    )""",
    re.IGNORECASE | re.VERBOSE,
)


def _reject_underscores(value):
    if isinstance(value, str) and "_" in value:  # Decimal() would accept "1_0"
        raise ValueError("factor must be a decimal number")
    return value


def _parse_quantity(text: str) -> Fraction:
    total = Fraction(0)
    for part in re.findall(rf"{_VULGAR}|[0-9./]+", text):
        if re.fullmatch(_VULGAR, part):
            part = unicodedata.normalize("NFKC", part).replace("⁄", "/")
        total += Fraction(part)
    return total


def _format_quantity(value: Fraction) -> str:
    amount = Decimal(value.numerator) / Decimal(value.denominator)
    # Three decimals, or three significant digits below 1 so small amounts don't become 0.
    rounded = Decimal(f"{amount:.3f}" if amount >= 1 else f"{amount:.3g}")
    text = f"{rounded:f}"
    return text.rstrip("0").rstrip(".") if "." in text else text


def _scale_ingredient(ingredient: str, factor: Fraction) -> str:
    match = _LEADING_QUANTITY.match(ingredient)
    if match is None:
        return ingredient
    indent, low, separator, high, unit_separator, _, unit_high = match.groups()
    separator, high = separator or unit_separator, high or unit_high
    low = _parse_quantity(low)
    scaled = indent + _format_quantity(low * factor)
    if high:
        high = _parse_quantity(high)
        if high < low:  # not a range; "1–1/2 cups" may mean one and a half
            return ingredient
        scaled += separator + _format_quantity(high * factor)
    return scaled + ingredient[match.end():]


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
