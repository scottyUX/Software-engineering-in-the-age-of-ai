"""Data Explorer — MCP server for Week 5.

Wraps an open country dataset and exposes it to an agent as two MCP tools over STDIO:

- search_countries(query, limit): find countries by (partial) name.
- get_country_details(name): currencies, languages, borders, and flag URL of one country.

Data source: the open `mledoze/countries` dataset (the data REST Countries was built
on), served as one JSON file from GitHub. No API key. It is fetched over HTTPS on the
first call and cached in memory. HTTP errors, connection errors, timeouts, and invalid
JSON are caught and returned to the agent as structured error messages, so an expected
failure never crashes the server.

Setup:
    pip install -r requirements.txt
Run (STDIO) — register this command in your MCP client (e.g. Claude Code / Claude Desktop):
    python server.py
"""
from typing import Annotated, Any

import httpx
from mcp.server.fastmcp import FastMCP
from pydantic import Field, Strict  # pydantic is installed as a dependency of mcp

DATA_URL = "https://raw.githubusercontent.com/mledoze/countries/master/countries.json"
# Each country has a 3-letter `cca3` code; its flag lives at this URL. The file names in
# the dataset are lowercase (`deu.svg`); the uppercase form (`DEU.svg`) returns HTTP 404.
FLAG_URL = "https://raw.githubusercontent.com/mledoze/countries/master/data/{cca3}.svg"

REQUEST_TIMEOUT_SECONDS = 30
MAX_QUERY_LENGTH = 100
MIN_LIMIT = 1
MAX_LIMIT = 50
MAX_CANDIDATES = 10

mcp = FastMCP("data-explorer")

_countries: list[dict] | None = None  # in-memory cache of the dataset


class DataSourceError(Exception):
    """The country dataset could not be loaded. The message is safe to show an agent."""


def load_countries() -> list[dict]:
    """Download the dataset once and cache it.

    Raises DataSourceError with a short, model-friendly message on any failure. A failed
    download is not cached, so the next call tries again.
    """
    global _countries
    if _countries is not None:
        return _countries

    try:
        resp = httpx.get(DATA_URL, timeout=REQUEST_TIMEOUT_SECONDS, follow_redirects=True)
        resp.raise_for_status()
        data = resp.json()
    # TimeoutException must be caught before RequestError: it is a subclass of it.
    except httpx.TimeoutException:
        raise DataSourceError(
            f"the country data source timed out after {REQUEST_TIMEOUT_SECONDS}s; "
            "try again later"
        ) from None
    except httpx.HTTPStatusError as exc:
        raise DataSourceError(
            f"the country data source returned HTTP {exc.response.status_code}; "
            "try again later"
        ) from None
    except httpx.RequestError as exc:
        raise DataSourceError(
            f"could not connect to the country data source ({type(exc).__name__}); "
            "check the network connection and try again"
        ) from None
    except ValueError:  # json.JSONDecodeError is a ValueError
        raise DataSourceError("the country data source returned invalid JSON") from None

    if not isinstance(data, list):
        raise DataSourceError(
            "the country data source returned an unexpected format (expected a list)"
        )
    # Keep only well-formed records so one bad entry cannot crash a tool.
    _countries = [c for c in data if _names(c) is not None]
    return _countries


def _names(country: object) -> tuple[str, str] | None:
    """Return (common, official) name of a record, or None if the record is malformed."""
    if not isinstance(country, dict):
        return None
    name = country.get("name")
    if not isinstance(name, dict):
        return None
    common, official = name.get("common"), name.get("official")
    if not isinstance(common, str) or not common:
        return None
    return common, official if isinstance(official, str) else common


def _validate_text(value: object, field: str) -> tuple[str | None, str | None]:
    """Validate a free-text argument. Returns (cleaned_value, None) or (None, error)."""
    if not isinstance(value, str):
        return None, f"{field} must be a string, got {type(value).__name__}"
    cleaned = value.strip()
    if not cleaned:
        return None, f"{field} must not be empty"
    if len(cleaned) > MAX_QUERY_LENGTH:
        return None, f"{field} must be at most {MAX_QUERY_LENGTH} characters"
    return cleaned, None


@mcp.tool()
def search_countries(
    query: Annotated[
        str, Strict(), Field(description="Part of a country name, e.g. 'united'.")
    ],
    # Strict: without it, pydantic would silently coerce true -> 1 and "5" -> 5.
    limit: Annotated[
        int, Strict(), Field(description="Maximum number of results, 1 to 50.")
    ] = 5,
) -> list[dict]:
    """Search countries by name (case-insensitive substring of the common or official name).

    Args:
        query: Part of a country name, e.g. "united" or "guinea". Must not be empty.
        limit: Maximum number of results to return, from 1 to 50. Defaults to 5.

    Returns a list of {name, capital, region, subregion}. An empty list means no country
    matched. On bad input or a data-source failure, returns [{"error": "<message>"}].
    """
    q, error = _validate_text(query, "query")
    if error:
        return [{"error": error}]
    # bool is a subclass of int in Python, so reject it explicitly.
    if isinstance(limit, bool) or not isinstance(limit, int):
        return [{"error": f"limit must be an integer, got {type(limit).__name__}"}]
    if not MIN_LIMIT <= limit <= MAX_LIMIT:
        return [{"error": f"limit must be between {MIN_LIMIT} and {MAX_LIMIT}, got {limit}"}]

    try:
        countries = load_countries()
    except DataSourceError as exc:
        return [{"error": str(exc)}]

    q = q.lower()
    results = []
    for c in countries:
        common, official = _names(c)
        if q in common.lower() or q in official.lower():
            results.append(
                {
                    "name": common,
                    "capital": (c.get("capital") or [None])[0],
                    "region": c.get("region"),
                    "subregion": c.get("subregion"),
                }
            )
            if len(results) == limit:
                break
    # No matches is not an error: return an empty list.
    return results


def _find_country(countries: list[dict], name: str) -> tuple[dict | None, dict | None]:
    """Resolve a user-supplied name to one country. Returns (country, None) or (None, error)."""
    key = name.casefold()

    # 1. Exact match on common/official name, ISO codes, or alternative spellings.
    for c in countries:
        common, official = _names(c)
        exact_keys = {common.casefold(), official.casefold()}
        for code_field in ("cca2", "cca3"):
            if isinstance(c.get(code_field), str):
                exact_keys.add(c[code_field].casefold())
        for alt in c.get("altSpellings") or []:
            if isinstance(alt, str):
                exact_keys.add(alt.casefold())
        if key in exact_keys:
            return c, None

    # 2. Otherwise, a substring match on the common/official name, if it is unique.
    partial = [
        c for c in countries
        if key in _names(c)[0].casefold() or key in _names(c)[1].casefold()
    ]
    if len(partial) == 1:
        return partial[0], None
    if not partial:
        return None, {
            "error": f"no country found matching '{name}'",
            "hint": "use search_countries to find the exact country name",
        }
    shown = partial[:MAX_CANDIDATES]
    message = f"'{name}' matches {len(partial)} countries; call again with one of the candidates"
    if len(partial) > len(shown):
        message += f" (showing {len(shown)} of {len(partial)}; or use search_countries)"
    return None, {"error": message, "candidates": [_names(c)[0] for c in shown]}


@mcp.tool()
def get_country_details(
    name: Annotated[
        str,
        Strict(),
        Field(description="Country name, ISO alpha-2/alpha-3 code, or alternative spelling."),
    ],
) -> dict[str, Any]:
    """Get the currencies, languages, bordering countries, and flag URL of one country.

    Args:
        name: Country name (common or official), ISO 3166 alpha-2/alpha-3 code, or a
            known alternative spelling, e.g. "Germany", "DEU", "USA". Case-insensitive.
            A unique partial name such as "bissau" also works.

    Returns {name, official_name, cca3, currencies, languages, borders, flag_url}.
    Countries without currencies, languages, or land borders return empty lists.
    On bad input, no match, an ambiguous name, or a data-source failure, returns
    {"error": "<message>"}, plus "hint" when no country matched and "candidates" (country
    names to retry with) when the name is ambiguous.
    """
    cleaned, error = _validate_text(name, "name")
    if error:
        return {"error": error}

    try:
        countries = load_countries()
    except DataSourceError as exc:
        return {"error": str(exc)}

    country, error = _find_country(countries, cleaned)
    if error:
        return error

    common, official = _names(country)
    by_code = {c.get("cca3"): _names(c)[0] for c in countries if c.get("cca3")}
    cca3 = country.get("cca3") if isinstance(country.get("cca3"), str) else None

    currencies = []
    for code, info in (country.get("currencies") or {}).items():
        info = info if isinstance(info, dict) else {}
        currencies.append({"code": code, "name": info.get("name"), "symbol": info.get("symbol")})

    languages = [
        {"code": code, "name": lang}
        for code, lang in (country.get("languages") or {}).items()
    ]

    borders = [
        {"code": code, "name": by_code.get(code, code)}
        for code in country.get("borders") or []
    ]

    return {
        "name": common,
        "official_name": official,
        "cca3": cca3,
        "currencies": currencies,
        "languages": languages,
        "borders": borders,
        "flag_url": FLAG_URL.format(cca3=cca3.lower()) if cca3 else None,
    }


if __name__ == "__main__":
    mcp.run()  # STDIO transport (the default)
