"""Data Explorer — MCP server skeleton for Week 4.

Wraps the free, no-key REST Countries API (https://restcountries.com) and exposes it
to an agent as MCP tools over STDIO. One tool is implemented as a worked example;
finish the second (and improve error handling) to complete the assignment.

Setup:
    pip install -r requirements.txt
Run (STDIO) — register this command in your MCP client (e.g. Claude Desktop / an IDE):
    python server.py
"""
from urllib.parse import quote

import httpx
from mcp.server.fastmcp import FastMCP

BASE_URL = "https://restcountries.com/v3.1"
mcp = FastMCP("data-explorer")
MAX_NAME_LENGTH = 100
MAX_LIMIT = 50


def validate_text(value: str, field_name: str) -> str | dict:
    """Validate a tool text parameter and return a cleaned value or error."""
    if not isinstance(value, str):
        return {"error": f"{field_name} must be a string"}

    cleaned = value.strip()
    if not cleaned:
        return {"error": f"{field_name} must not be empty"}
    if len(cleaned) > MAX_NAME_LENGTH:
        return {"error": f"{field_name} must be {MAX_NAME_LENGTH} characters or fewer"}
    if any(ord(char) < 32 for char in cleaned):
        return {"error": f"{field_name} contains invalid characters"}
    return cleaned


def fetch_countries(path: str) -> tuple[list[dict] | None, dict | None, int | None]:
    """Fetch and decode a REST Countries response with structured failures."""
    try:
        resp = httpx.get(path, timeout=10, follow_redirects=True)
        if resp.status_code == 404:
            return None, None, 404
        if resp.status_code == 400:
            return None, {"error": "invalid request to the countries API"}, resp.status_code
        if resp.status_code == 422:
            return None, {"error": "the countries API could not process this request"}, resp.status_code
        resp.raise_for_status()
        payload = resp.json()
    except httpx.TimeoutException:
        return None, {"error": "countries API request timed out"}, None
    except httpx.HTTPError as exc:
        return None, {"error": f"upstream request failed: {exc}"}, None
    except (TypeError, ValueError):
        return None, {"error": "countries API returned invalid JSON"}, None

    if not isinstance(payload, list) or not all(isinstance(item, dict) for item in payload):
        return None, {"error": "countries API returned an unexpected response"}, None
    return payload, None, resp.status_code


@mcp.tool()
def search_countries(query: str, limit: int = 5) -> list[dict]:
    """Search countries by name. Returns a list of {name, capital, region, population}.

    This tool is a WORKED EXAMPLE — study how it validates input, calls the API,
    handles errors, and returns model-friendly data.
    """
    cleaned_query = validate_text(query, "query")
    if isinstance(cleaned_query, dict):
        return [cleaned_query]
    if isinstance(limit, bool) or not isinstance(limit, int):
        return [{"error": "limit must be an integer"}]
    if limit < 1 or limit > MAX_LIMIT:
        return [{"error": f"limit must be between 1 and {MAX_LIMIT}"}]

    payload, error, status = fetch_countries(
        f"{BASE_URL}/name/{quote(cleaned_query, safe='')}"
    )
    if error:
        return [error]
    if status == 404:
        return []  # no matches is not an error

    results = []
    for c in payload[:limit]:
        results.append(
            {
                "name": c.get("name", {}).get("common"),
                "capital": (c.get("capital") or [None])[0],
                "region": c.get("region"),
                "population": c.get("population"),
            }
        )
    return results


@mcp.tool()
def get_country_details(name: str) -> dict:
    """Get details for a country by name.

    Returns name, currencies, languages, borders, and a PNG flag URL.
    """
    cleaned_name = validate_text(name, "name")
    if isinstance(cleaned_name, dict):
        return cleaned_name

    payload, error, status = fetch_countries(
        f"{BASE_URL}/name/{quote(cleaned_name, safe='')}"
    )
    if error:
        return error
    if status == 404:
        return {"error": f"no country found for '{cleaned_name}'"}

    country = None
    requested = cleaned_name.casefold()
    for candidate in payload:
        country_name = candidate.get("name", {})
        common = country_name.get("common")
        official = country_name.get("official")
        if (
            isinstance(common, str)
            and common.casefold() == requested
        ) or (
            isinstance(official, str)
            and official.casefold() == requested
        ):
            country = candidate
            break
    if country is None:
        country = payload[0]

    flags = country.get("flags")
    flags = flags if isinstance(flags, dict) else {}
    return {
        "name": country.get("name", {}).get("common"),
        "currencies": (
            country.get("currencies")
            if isinstance(country.get("currencies"), dict)
            else {}
        ),
        "languages": (
            country.get("languages")
            if isinstance(country.get("languages"), dict)
            else {}
        ),
        "borders": (
            country.get("borders")
            if isinstance(country.get("borders"), list)
            else []
        ),
        "flag": flags.get("png") or flags.get("svg"),
    }


if __name__ == "__main__":
    mcp.run()
