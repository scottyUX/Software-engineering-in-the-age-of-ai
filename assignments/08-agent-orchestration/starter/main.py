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
import math
import re
import sqlite3
from contextlib import closing
from decimal import Decimal
from pathlib import Path

from fastapi import FastAPI, HTTPException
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


@app.get("/recipes")
def list_recipes(tag: str | None = None):
    with closing(get_db()) as conn:
        rows = conn.execute("SELECT * FROM recipes ORDER BY id").fetchall()
    recipes = [_row_to_recipe(r) for r in rows]
    if tag is not None:
        # Exact, case-sensitive match against the recipe's tag list.
        recipes = [r for r in recipes if tag in r["tags"]]
    return recipes


@app.get("/recipes/{recipe_id}")
def get_recipe(recipe_id: int):
    with closing(get_db()) as conn:
        row = conn.execute("SELECT * FROM recipes WHERE id = ?", (recipe_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="unknown recipe")
    return _row_to_recipe(row)


def _parse_ids(raw: str) -> list[int]:
    """Parse "1,2,3" into unique positive ints, keeping first-seen order."""
    ids: list[int] = []
    for part in raw.split(","):
        part = part.strip()
        if not part:
            raise HTTPException(status_code=422, detail="ids must not contain empty values")
        try:
            value = int(part)
        except ValueError:
            raise HTTPException(status_code=422, detail=f"invalid recipe id: {part!r}")
        if value <= 0:
            raise HTTPException(status_code=422, detail=f"invalid recipe id: {part!r}")
        if value not in ids:
            ids.append(value)
    return ids


@app.get("/shopping-list")
def shopping_list(ids: str):
    recipe_ids = _parse_ids(ids)
    placeholders = ",".join("?" * len(recipe_ids))
    with closing(get_db()) as conn:
        rows = conn.execute(
            f"SELECT * FROM recipes WHERE id IN ({placeholders})", recipe_ids
        ).fetchall()
    by_id = {row["id"]: _row_to_recipe(row) for row in rows}
    missing = [rid for rid in recipe_ids if rid not in by_id]
    if missing:
        raise HTTPException(status_code=404, detail={"message": "unknown recipe", "missing_ids": missing})

    seen: set[str] = set()
    ingredients: list[str] = []
    for rid in recipe_ids:
        for item in by_id[rid]["ingredients"]:
            cleaned = item.strip()
            key = cleaned.casefold()
            if cleaned and key not in seen:
                seen.add(key)
                ingredients.append(cleaned)
    return {"recipe_ids": recipe_ids, "ingredients": ingredients}


# --- Ingredient scaling -------------------------------------------------------

MAX_SCALE_FACTOR = 1000.0

# A leading quantity: mixed number ("1 1/2"), fraction ("1/2"), decimal ("1.5",
# ".5") or integer ("200"). The lookahead rejects quantities we cannot read
# unambiguously — comma decimals ("1,5"), ranges ("1-2"), malformed fractions —
# so those ingredients are returned unchanged instead of being scaled wrongly.
# The second lookahead branch stops a failed mixed number ("2 1/2-3", "1 1/2/4")
# from backtracking to its whole-number part and scaling only that.
_QUANTITY_RE = re.compile(
    r"^(?P<lead>\s*)"
    r"(?P<qty>\d+\s+\d+/\d+|\d+/\d+|\d+\.\d+|\.\d+|\d+)"
    r"(?![\d.,/\-–]|\s+\d+[.,/\-–])"
)


def _parse_quantity(text: str) -> float | None:
    parts = text.split()
    total = 0.0
    for part in parts:
        if "/" in part:
            num, den = part.split("/")
            if int(den) == 0:
                return None
            total += int(num) / int(den)
        else:
            total += float(part)
    return total


def _format_quantity(value: float) -> str:
    rounded = round(value, 3)
    if rounded == 0:
        # Very small results: keep 3 significant digits rather than "0", written
        # in plain positional notation (0.000001), never scientific (1e-06).
        return format(Decimal(f"{value:.3g}"), "f")
    if rounded == int(rounded):
        return str(int(rounded))
    return f"{rounded:.3f}".rstrip("0").rstrip(".")


def _scale_ingredient(item: str, factor: float) -> str:
    match = _QUANTITY_RE.match(item)
    if match is None:
        return item  # no leading numeric quantity, e.g. "salt to taste"
    try:
        quantity = _parse_quantity(match.group("qty"))
        if quantity is None or not math.isfinite(quantity * factor):
            return item
        scaled = _format_quantity(quantity * factor)
    except (ValueError, OverflowError):
        # Quantities too large to represent (huge digit strings, int/float
        # overflow) cannot be scaled meaningfully: keep the ingredient as is.
        return item
    return f"{match.group('lead')}{scaled}{item[match.end():]}"


@app.get("/recipes/{recipe_id}/scaled")
def scaled_recipe(recipe_id: int, factor: float):
    if not math.isfinite(factor) or factor <= 0 or factor > MAX_SCALE_FACTOR:
        raise HTTPException(
            status_code=422,
            detail=f"factor must be a number greater than 0 and at most {MAX_SCALE_FACTOR:g}",
        )
    recipe = get_recipe(recipe_id)  # raises 404 for unknown recipes; read-only
    recipe["ingredients"] = [_scale_ingredient(i, factor) for i in recipe["ingredients"]]
    recipe["factor"] = factor
    return recipe
