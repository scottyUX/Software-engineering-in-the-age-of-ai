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


_VULGAR_FRACTION = "[¼-¾⅐-⅞]"
# "1½", "1 1/2", "1/2", "1.5" or "200". Digit counts are bounded so int() can't hit its size limit,
# and fractions have a one-digit numerator so that ratios ("80/20 ground beef") aren't read as one.
_QUANTITY = (
    rf"(?:(?:[0-9]{{1,9}} ?)?{_VULGAR_FRACTION}|(?:[0-9]{{1,9}} )?[0-9]/[1-9][0-9]?"
    r"|[0-9]{0,9}\.[0-9]{1,9}|[0-9]{1,9})"
)
# <indent><quantity>[<separator><quantity>]<rest>, where rest starts with a word. That rules out
# "2% milk" and "1-inch piece"; "00 flour" and "2nd cut" aren't amounts either.
_INGREDIENT = re.compile(
    rf"(\s*)(?!0[0-9])({_QUANTITY})(?:(\s*[-–]\s*|\s+(?:to|or)\s+)({_QUANTITY}))?"
    r"(?!(?:st|nd|rd|th)\b)(\s*(?:[^\W\d_].*)?)",
    re.IGNORECASE | re.DOTALL,
)
_NUMERAL = rf"(?:\d|{_VULGAR_FRACTION})"
_NUMBER = r"\b(?:one|two|three|four|five|six|seven|eight|nine|ten)\b(?!-)"  # not "five-spice"
_UNIT = (
    r"\b(?:[kmcd]?[gl]|(?:kilo|milli|centi|deci)?(?:gram(?:me)?|lit(?:er|re))|kilo|lb|pound|oz|ounce"
    r"|cup|tbsp?|tablespoon|tsp|teaspoon|pint|quart|gallon|pinch|dash|handful)(?:e?s)?\b"
)
# Percentages, and open-ended extras ("plus more for greasing"), don't state a second amount.
_NOT_AN_AMOUNT = re.compile(
    r"\d[\d.–-]{0,20} ?%|\bor\s+more\b|(?:\bplus|\+)\s+(?:a\s+little\s+)?(?:more|extra|additional)\b"
    r"(?=\s+(?:for|to|as|if)\b|\s*(?:,|$))",
    re.IGNORECASE,
)
# Where a second amount can be stated in the text after the quantity. Text after a comma is
# otherwise description ("cut into 2 cm pieces").
_SECOND_AMOUNT = re.compile(
    rf"""
    \A[^,]*{_NUMERAL}                                       # 4 oz
    | \A\s*\w+\s+{_NUMBER}                                  # eggs two yolks
    | (?:\A\s*|{_UNIT}\W*)(?:\b(?:and|or|to)\b|&)           # cup and pinch salt
    | \b(?:plus|minus)\b | \+ | (?<!-)\bless\b(?!-)         # cup milk less tablespoon
    | (?:,|\(|&|\band\b|\bor\b)\s*(?:(?:about|around|roughly|approximately)\s+)?{_NUMERAL}
    | (?<!half[\s-])(?:\(|&|\band\b|\bor\b)[\s-]*           # eggs and a yolk; not "half and half"
      (?:(?:about|around|roughly|approximately)\s+)?
      (?:\b(?:an?|another|half|couple|few)\b|{_NUMBER}|{_UNIT})
    | {_UNIT}\W+\w+\b.*{_UNIT}                              # kg hundred grams; not "oz pound cake"
    """,
    re.IGNORECASE | re.DOTALL | re.VERBOSE,
)


def _reject_underscores(value):
    if isinstance(value, str) and "_" in value:  # Decimal() would accept "1_0"
        raise ValueError("factor must be a decimal number")
    return value


def _parse_quantity(text: str) -> Fraction:
    # "1½" -> "1 ½" -> "1 1⁄2" -> "1 1/2"
    spaced = re.sub(f"({_VULGAR_FRACTION})", r" \1", text)
    ascii_text = unicodedata.normalize("NFKC", spaced).replace("\N{FRACTION SLASH}", "/")
    return sum(map(Fraction, ascii_text.split()), Fraction(0))


def _format_quantity(value: Fraction) -> str:
    amount = Decimal(value.numerator) / Decimal(value.denominator)
    # Three decimals, or three significant digits below 1 so small amounts don't become 0.
    rounded = Decimal(f"{amount:.3f}" if amount >= 1 else f"{amount:.3g}")
    text = f"{rounded:f}"
    return text.rstrip("0").rstrip(".") if "." in text else text


def _scale_ingredient(ingredient: str, factor: Fraction) -> str:
    """Scale the leading quantity; text that may hold a second amount is left unchanged."""
    match = _INGREDIENT.fullmatch(ingredient)
    if match is None:
        return ingredient
    indent, low_text, separator, high_text, rest = match.groups()
    if _SECOND_AMOUNT.search(_NOT_AN_AMOUNT.sub(" ", rest)):  # don't scale only half of "2 lb 4 oz beef" or "1 cup and a half milk"
        return ingredient
    low = _parse_quantity(low_text)
    if high_text is None:
        return indent + _format_quantity(low * factor) + rest
    high = _parse_quantity(high_text)
    if high < low:  # not a range; "1-1/2 cups" may mean one and a half
        return ingredient
    scaled = _format_quantity(low * factor) + separator + _format_quantity(high * factor)
    return indent + scaled + rest


@app.get("/recipes/{recipe_id}/scaled")
def get_scaled_recipe(
    recipe_id: int,
    factor: Annotated[
        Decimal,
        BeforeValidator(_reject_underscores),
        Query(ge=0.000001, le=1000, decimal_places=20),  # decimal_places bounds the exact math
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
