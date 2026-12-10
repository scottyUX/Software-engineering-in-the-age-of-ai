"""Pure helpers for scaling ingredient quantities (no FastAPI imports).

An ingredient may start with a quantity, e.g. "200 g flour", "1.5 cups milk",
"1/2 tsp salt", "1 1/2 cups sugar", "1,000 g flour" or a range like "2-3 eggs",
"2–3 eggs" or "2 to 3 eggs". Only that leading quantity is scaled; everything
else is left untouched ("2 400 g tins" -> "4 400 g tins").

Choices:
- Thousands separators are read as part of the number and the result is
  written without them: "1,000 g flour" x2 -> "2000 g flour".
- If the leading text is not a clean quantity (e.g. the comma decimal "2,5 kg",
  "1/0 cup" or a number longer than 15 digits), the ingredient is returned
  unchanged rather than partly scaled.
"""

import math
import re
from fractions import Fraction

# Digit runs are capped at 15 so huge numbers in stored text are left alone
# instead of hitting Python's int/str conversion limit.
_DIGITS = r"\d{1,15}"
_NUMBER = rf"(?:\d{{1,3}}(?:,\d{{3}}){{1,5}}|{_DIGITS})(?:\.{_DIGITS})?"
_FRACTION = rf"{_DIGITS}/0{{0,14}}[1-9]\d{{0,14}}"  # denominator must be non-zero
# A single amount: mixed number ("1 1/2"), fraction ("1/2") or number ("1.5").
_AMOUNT = rf"(?:{_DIGITS}\s+{_FRACTION}|{_FRACTION}|{_NUMBER})"
# Hyphen, en dash or em dash (optionally spaced), or the word "to".
_RANGE_SEP = r"(?:\s*[-–—]\s*|\s+to\s+)"
# What may NOT follow a quantity, so that nothing is ever partly scaled:
#   [\d./]                  more number characters: "1.2.3", "1/0", 16+ digits
#   ,\d                     a comma decimal: "2,5 kg"
#   \s+\d+/                 a mixed number with a bad fraction: "2 1/0 cups"
#   \s*(?:[-–—]|to)\s*\d    a range whose second end did not parse: "2-1/0",
#                           "2 to3"
_NOT_A_CLEAN_END = r"(?![\d./]|,\d|\s+\d+/|\s*(?:[-–—]|to)\s*\d)"
_LEADING_QUANTITY = re.compile(
    rf"^(?P<lead>\s*)(?P<low>{_AMOUNT})(?:(?P<sep>{_RANGE_SEP})(?P<high>{_AMOUNT}))?"
    + _NOT_A_CLEAN_END
)
_DECIMAL_PLACES = 2  # used for amounts >= 0.01
_SIGNIFICANT_FIGURES = 2  # used for smaller amounts, so they never show as "0"


def parse_amount(text: str) -> Fraction:
    """Parse "200", "1,000", "1.5", "1/2" or "1 1/2" into an exact Fraction."""
    return sum((Fraction(part) for part in text.replace(",", "").split()), Fraction(0))


def _decimal_places(value: Fraction) -> int:
    """Decimal places to show: 2, or enough for 2 significant figures if smaller."""
    if value == 0 or value >= Fraction(1, 10**_DECIMAL_PLACES):
        return _DECIMAL_PLACES
    leading_zeros = 0
    while value * 10 ** (leading_zeros + 1) < 1:
        leading_zeros += 1
    return leading_zeros + _SIGNIFICANT_FIGURES


def format_amount(value: Fraction) -> str:
    """Render a non-negative amount readably, rounding halves up.

    400 not 400.0; 0.33 not 0.3333...; 1/8 -> 0.13; small amounts keep two
    significant figures (0.001 -> 0.001, 0.0001234 -> 0.00012), never "0".
    Uses exact integer arithmetic, so any size of amount works.
    """
    places = _decimal_places(value)
    units = math.floor(value * 10**places + Fraction(1, 2))
    whole, fraction = divmod(units, 10**places)
    fraction_digits = str(fraction).rjust(places, "0").rstrip("0")
    return f"{whole}.{fraction_digits}" if fraction_digits else str(whole)


def scale_ingredient(ingredient: str, factor: Fraction) -> str:
    """Multiply the leading quantity (or both ends of a range) by factor."""
    match = _LEADING_QUANTITY.match(ingredient)
    if match is None:
        return ingredient
    scaled = format_amount(parse_amount(match["low"]) * factor)
    if match["high"] is not None:
        high = format_amount(parse_amount(match["high"]) * factor)
        scaled = f"{scaled}{match['sep']}{high}"
    return match["lead"] + scaled + ingredient[match.end() :]


def scale_ingredients(ingredients: list[str], factor: float) -> list[str]:
    """Scale every ingredient in a list; factor must be a finite number > 0."""
    exact_factor = Fraction(str(factor))
    return [scale_ingredient(item, exact_factor) for item in ingredients]
