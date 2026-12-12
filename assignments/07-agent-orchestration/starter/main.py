"""Recipe Box — starter app for Week 7.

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
        return [r for r in recipes if tag in r["tags"]]
    return recipes


@app.get("/recipes/{recipe_id}")
def get_recipe(recipe_id: int):
    with closing(get_db()) as conn:
        row = conn.execute(
            "SELECT * FROM recipes WHERE id = ?", (recipe_id,)
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="unknown recipe")
    return _row_to_recipe(row)


_LEADING_QTY_RE = re.compile(
    r"^(\s*)(?:(\d+)\s+(\d+)/(\d+)|(\d+)/(\d+)|(\d+(?:\.\d+)?))(?!\s*%)(?=$|\s|[a-zA-Z])(.*)$"
)


def _format_quantity(value: Decimal) -> str:
    """Format a scaled Decimal quantity without trailing zeros or float noise."""
    if 0 < value < Decimal("0.000001"):
        return f"{value.normalize():f}"
    formatted = f"{value:.6f}".rstrip("0").rstrip(".")
    return formatted or "0"


def _scale_ingredient(ingredient: str, factor: Decimal) -> str:
    """Scale a leading numeric or fractional quantity in an ingredient string."""
    match = _LEADING_QTY_RE.match(ingredient)
    if not match:
        return ingredient

    leading_ws, whole, mixed_num, mixed_den, frac_num, frac_den, dec, rest = (
        match.groups()
    )
    if whole is not None or frac_num is not None:
        num = mixed_num if whole is not None else frac_num
        den = int(mixed_den if whole is not None else frac_den)
        if den == 0:
            return ingredient
        qty = Decimal(whole or 0) + Decimal(num) / Decimal(den)
    else:
        qty = Decimal(dec)

    scaled = qty * factor
    return f"{leading_ws}{_format_quantity(scaled)}{rest}"


@app.get("/recipes/{recipe_id}/scaled")
def get_scaled_recipe(recipe_id: int, factor: float):
    """Return a recipe with all leading ingredient quantities scaled by factor."""
    if not math.isfinite(factor) or factor <= 0:
        raise HTTPException(
            status_code=400, detail="factor must be a positive finite number"
        )
    recipe = get_recipe(recipe_id)
    decimal_factor = Decimal(str(factor))
    return {
        **recipe,
        "ingredients": [
            _scale_ingredient(item, decimal_factor) for item in recipe["ingredients"]
        ],
    }


def _parse_recipe_ids(ids: str | None) -> list[int]:
    """Parse a comma-separated list of recipe IDs, preserving order and deduplicating."""
    if not ids or not ids.strip():
        return []
    parsed: list[int] = []
    seen: set[int] = set()
    for raw in ids.split(","):
        token = raw.strip()
        if not token:
            continue
        try:
            rid = int(token)
        except ValueError as exc:
            raise HTTPException(
                status_code=400, detail=f"invalid recipe id: {token}"
            ) from exc
        if rid <= 0:
            raise HTTPException(status_code=400, detail=f"invalid recipe id: {token}")
        if rid not in seen:
            seen.add(rid)
            parsed.append(rid)
    return parsed


@app.get("/shopping-list")
def get_shopping_list(ids: str | None = None):
    """Merge ingredients from the requested recipes into an order-preserving, de-duplicated list."""
    recipe_ids = _parse_recipe_ids(ids)
    if not recipe_ids:
        return {"ingredients": []}

    placeholders = ",".join("?" for _ in recipe_ids)
    with closing(get_db()) as conn:
        rows = conn.execute(
            f"SELECT id, ingredients FROM recipes WHERE id IN ({placeholders})",
            recipe_ids,
        ).fetchall()

    by_id = {row["id"]: json.loads(row["ingredients"]) for row in rows}
    missing = [rid for rid in recipe_ids if rid not in by_id]
    if missing:
        raise HTTPException(status_code=404, detail=f"unknown recipe(s): {missing}")

    ingredients: list[str] = []
    seen_ingredients: set[str] = set()
    for rid in recipe_ids:
        for item in by_id[rid]:
            cleaned = item.strip()
            key = cleaned.casefold()
            if cleaned and key not in seen_ingredients:
                seen_ingredients.add(key)
                ingredients.append(cleaned)

    return {"ingredients": ingredients}
