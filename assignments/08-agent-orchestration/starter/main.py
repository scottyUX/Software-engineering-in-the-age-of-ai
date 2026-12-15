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
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

BASE = Path(__file__).parent
DB_PATH = BASE / "recipes.db"

app = FastAPI(title="Recipe Box")

_QUANTITY_PATTERN = re.compile(
    r"(?<![\w./])(?:"
    r"(?P<mixed>\d+\s+\d+\s*/\s*\d+)"
    r"|(?P<fraction>\d+\s*/\s*\d+)"
    r"|(?P<decimal>\d+(?:\.\d+)?)"
    r")"
    r"(?![\w./])"
)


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
    if tag is None:
        return recipes

    wanted_tag = tag.strip().casefold()
    if not wanted_tag:
        return []
    return [
        recipe
        for recipe in recipes
        if any(isinstance(recipe_tag, str) and recipe_tag.casefold() == wanted_tag
               for recipe_tag in recipe["tags"])
    ]


@app.get("/shopping-list")
def shopping_list(ids: str | None = None):
    if ids is None:
        return []

    shopping_items: list[str] = []
    seen: set[str] = set()

    with closing(get_db()) as conn:
        for raw_id in ids.split(","):
            try:
                recipe_id = int(raw_id.strip())
            except (TypeError, ValueError):
                continue
            if recipe_id <= 0 or recipe_id > 2_147_483_647:
                continue

            row = conn.execute(
                "SELECT ingredients FROM recipes WHERE id = ?",
                (recipe_id,),
            ).fetchone()
            if row is None:
                continue

            for ingredient in json.loads(row["ingredients"]):
                if not isinstance(ingredient, str):
                    continue
                item = ingredient.strip()
                if not item:
                    continue
                key = item.casefold()
                if key not in seen:
                    seen.add(key)
                    shopping_items.append(item)

    return shopping_items


@app.get("/recipes/{recipe_id}")
def get_recipe(recipe_id: int):
    with closing(get_db()) as conn:
        row = conn.execute("SELECT * FROM recipes WHERE id = ?", (recipe_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="unknown recipe")
    return _row_to_recipe(row)


def _format_quantity(quantity: Decimal) -> str:
    formatted = format(quantity, "f")
    if "." in formatted:
        formatted = formatted.rstrip("0").rstrip(".")
    return formatted


@app.get("/recipes/{recipe_id}/scaled")
def get_scaled_recipe(recipe_id: int, factor: Decimal):
    if not factor.is_finite() or factor <= 0:
        raise HTTPException(status_code=422, detail="factor must be finite and greater than 0")

    with closing(get_db()) as conn:
        row = conn.execute("SELECT * FROM recipes WHERE id = ?", (recipe_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="unknown recipe")

    recipe = _row_to_recipe(row)
    scaled_ingredients = []
    for ingredient in recipe["ingredients"]:
        def scale_match(match: re.Match) -> str:
            if match.group("mixed"):
                whole, fraction = re.split(r"\s+", match.group("mixed"), maxsplit=1)
                numerator, denominator = re.split(r"\s*/\s*", fraction)
                numerator = str(int(whole) * int(denominator) + int(numerator))
            elif match.group("fraction"):
                numerator, denominator = re.split(r"\s*/\s*", match.group("fraction"))
            else:
                return _format_quantity(Decimal(match.group("decimal")) * factor)

            if int(denominator) == 0:
                return match.group(0)
            quantity = Decimal(numerator) * factor / Decimal(denominator)
            return _format_quantity(quantity)

        scaled_ingredients.append(_QUANTITY_PATTERN.sub(scale_match, ingredient))

    recipe["ingredients"] = scaled_ingredients
    return recipe
