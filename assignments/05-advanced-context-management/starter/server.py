"""Data Explorer — MCP server skeleton for Week 5.

Wraps an open country dataset and exposes it to an agent as MCP tools over STDIO.
One tool is implemented as a worked example; finish the second (and improve error
handling) to complete the assignment.

Data source: the open `mledoze/countries` dataset (the data REST Countries was built
on), served as one JSON file from GitHub. No API key. It is fetched over HTTPS on the
first call and cached in memory, so HTTP errors and timeouts are still real failure
modes your tools must handle.

Setup:
    pip install -r requirements.txt
Run (STDIO) — register this command in your MCP client (e.g. Claude Desktop / an IDE):
    python server.py
"""
import httpx # HTTP client library that handles requests
from mcp.server.fastmcp import FastMCP # FastMCP is a helper function from the mcp SDK to handle message parsing

DATA_URL = "https://raw.githubusercontent.com/mledoze/countries/master/countries.json"
# Each country has a 3-letter `cca3` code; its flag lives at this URL.
# Where we are getting the data from
FLAG_URL = "https://raw.githubusercontent.com/mledoze/countries/master/data/{cca3}.svg"
# a URL to get the country's flag
MAX_SEARCH_LIMIT = 50

mcp = FastMCP("data-explorer")  # Sets up an MCP server with the name data-explorer

_countries: list[dict] | None = None  # in-memory cache of the dataset
# keeps a copy of all the countries and its information
# _ means it is an internal variable not being used by other files


def load_countries() -> list[dict]: # returns key-value pairs for each country
    """Download the dataset once and cache it. Raises httpx.HTTPError or ValueError on failure."""
    global _countries
    if _countries is None:
        resp = httpx.get(DATA_URL, timeout=30, follow_redirects=True)
        resp.raise_for_status()
        data = resp.json()
        if not isinstance(data, list):
            raise ValueError("unexpected dataset format: expected a list")
        _countries = data
    return _countries


def _load_countries_or_error() -> tuple[list[dict] | None, str | None]:
    """Return (countries, None) on success, or (None, error_message) on failure."""
    try:
        return load_countries(), None
    except (httpx.HTTPError, ValueError) as exc: # if http request or JSON parsing fails
        return None, f"upstream request failed: {exc}"

# on first call, load_countries checks if _countries variable is populated
# if not populated, runs the call to receive all the information and is cached.
# lazily loading: only fetching when it is the first time you need it.
# Why lazy load: quick startup and wasted bandwidth

# search_countries = mcp.tool(search_countries)
# doc string: triple quoted which acts as documentation for humans -> MCP uses it as description
# tool name -> python signature for JSON input schema
@mcp.tool() # mcp.tool wraps around this function and determines when to call it. 
def search_countries(query: str, limit: int = 5) -> list[dict]:
    """Search countries by name. Returns a list of {name, capital, region, subregion}.

    This tool is a WORKED EXAMPLE — study how it validates input, fetches the data,
    handles errors, and returns model-friendly data.
    """
    if not isinstance(query, str) or not query.strip(): # query is country name
        return [{"error": "query must not be empty"}]
    if isinstance(limit, bool) or not isinstance(limit, int) or limit <= 0:
        return [{"error": "limit must be a positive integer"}]

    countries, err = _load_countries_or_error() # sees if _countries is populated
    if err is not None or countries is None:
        return [{"error": err or "upstream request failed"}]

    q = query.strip().lower()
    matches = [
        c for c in countries
        if q in c.get("name", {}).get("common", "").lower()
        or q in c.get("name", {}).get("official", "").lower() # [name][common] gives you country name
    ]
    # No matches is not an error: return an empty list.
    results = []
    for c in matches[: min(limit, MAX_SEARCH_LIMIT)]:
        results.append(
            {
                "name": c.get("name", {}).get("common"),
                "capital": (c.get("capital") or [None])[0],
                "region": c.get("region"),
                "subregion": c.get("subregion"),
            }
        )
    return results


# TODO: Implement a SECOND tool, get_country_details(name), returning currencies,
# languages, borders, and the flag URL. Reuse the error-handling pattern above.
# Useful fields on each country record:
#   c["currencies"]  -> {"EUR": {"name": "Euro", "symbol": "€"}, ...}
#   c["languages"]   -> {"deu": "German", ...}
#   c["borders"]     -> ["AUT", "BEL", ...]   (cca3 codes of neighbours)
#   c["cca3"]        -> "DEU"                  (use FLAG_URL.format(cca3=...))
@mcp.tool()
def get_country_details(name: str) -> dict:
    """Get detailed info for a single country by name (or 3-letter cca3 code).

    Returns {name, currencies, languages, borders, flag_url}, or {error} on
    invalid input, network failure, or when no unique match is found.
    """
    if not isinstance(name, str) or not name.strip():
        return {"error": "name must not be empty"}

    countries, err = _load_countries_or_error()
    if err is not None or countries is None:
        return {"error": err or "upstream request failed"}

    target = name.strip().lower()

    # Prefer an exact match (common name, official name, or cca3 code).
    exact_matches = [
        c
        for c in countries
        if target
        in (
            c.get("name", {}).get("common", "").lower(),
            c.get("name", {}).get("official", "").lower(),
            c.get("cca3", "").lower(),
        )
    ]
    if exact_matches:
        match = exact_matches[0]
    else:
        partial_matches = [
            c
            for c in countries
            if target in c.get("name", {}).get("common", "").lower()
            or target in c.get("name", {}).get("official", "").lower()
        ]
        if not partial_matches:
            return {"error": f"country not found: {name.strip()}"}
        if len(partial_matches) > 1:
            candidates = [
                c.get("name", {}).get("common", "unknown")
                for c in partial_matches[:5]
            ]
            return {
                "error": f"ambiguous country name '{name.strip()}'; matches: {', '.join(candidates)}"
            }
        match = partial_matches[0]

    cca3 = (match.get("cca3") or "").strip().lower()
    return {
        "name": match.get("name", {}).get("common") or name.strip(),
        "currencies": match.get("currencies") or {},
        "languages": match.get("languages") or {},
        "borders": match.get("borders") or [],
        "flag_url": FLAG_URL.format(cca3=cca3) if cca3 else None,
    }



if __name__ == "__main__":
    mcp.run() # runs a local stdio server
