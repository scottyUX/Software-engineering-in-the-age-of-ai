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

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel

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


_FRACTION_CHARS = {"½": "1/2", "¼": "1/4", "¾": "3/4", "⅓": "1/3", "⅔": "2/3"}
# "1½", "½", "1 1/2", "1/2", "1.5" or "200"
_QUANTITY = r"(?:(?:[0-9]+\s*)?[½¼¾⅓⅔]|(?:[0-9]+\s+)?[0-9]+/[0-9]+|[0-9]*\.[0-9]+|[0-9]+)"
# The lookahead rejects "2% milk", "7-grain bread" and unsupported characters ("1⅛"); the final
# class rejects any second number.
_INGREDIENT = re.compile(
    rf"(\s*)({_QUANTITY})(?:(\s*(?:-|–|to)\s*)({_QUANTITY}))?"
    r"(?!\s*[%⅐-⅞]|-[^\W\d_])([^\d½¼¾⅓⅔]*)"
)


def _scale_quantity(text: str, factor: Fraction) -> str:
    for char, fraction in _FRACTION_CHARS.items():
        text = text.replace(char, f" {fraction}")
    total = Fraction(0)
    for part in text.split():
        numerator, _, denominator = part.partition("/")
        # Decimal, unlike int, parses and prints any number of digits.
        total += Fraction(Decimal(numerator)) / Fraction(Decimal(denominator or 1))
    total *= factor
    # Round half up, but never round a nonzero amount to 0.
    thousandths = max(int(total * 1000 + Fraction(1, 2)), int(total > 0))
    digits = f"{Decimal(thousandths):f}".rjust(4, "0")
    return f"{digits[:-3]}.{digits[-3:]}".rstrip("0").rstrip(".")


def _scale_ingredient(ingredient: str, factor: Fraction) -> str:
    """Scale the leading quantity or range; leave text with any other number unchanged.

    Words are never read as numbers: "2 eggs and one yolk" doubles to "4 eggs and one yolk".
    """
    match = _INGREDIENT.fullmatch(ingredient)
    if match is None:
        return ingredient
    indent, low, separator, high, rest = match.groups()
    try:
        scaled = _scale_quantity(low, factor)
        if high:
            scaled += separator + _scale_quantity(high, factor)
    except ZeroDivisionError:  # "1/0 cup"
        return ingredient
    return indent + scaled + rest


@app.get("/recipes/{recipe_id}/scaled")
def get_scaled_recipe(recipe_id: int, factor: str = Query(pattern=r"^[0-9]*\.?[0-9]+$")):
    if not 0 < Decimal(factor) <= 1000:
        raise HTTPException(status_code=422, detail="factor must be > 0 and <= 1000")
    if abs(recipe_id) >= 2**63:  # outside SQLite's integer range
        raise HTTPException(status_code=404, detail="unknown recipe")
    recipe = get_recipe(recipe_id)
    exact = Fraction(Decimal(factor))
    recipe["ingredients"] = [_scale_ingredient(i, exact) for i in recipe["ingredients"]]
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
