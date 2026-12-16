"""Data Explorer — MCP server for country data over STDIO."""

import httpx
from mcp.server.fastmcp import FastMCP

DATA_URL = "https://raw.githubusercontent.com/mledoze/countries/master/countries.json"
FLAG_URL = "https://raw.githubusercontent.com/mledoze/countries/master/data/{cca3}.svg"

mcp = FastMCP("data-explorer")

_countries: list[dict] | None = None


def load_countries() -> list[dict]:
    """Download and cache the country dataset."""
    global _countries

    if _countries is None:
        response = httpx.get(DATA_URL, timeout=15, follow_redirects=True)
        response.raise_for_status()
        data = response.json()

        if not isinstance(data, list):
            raise ValueError("The country dataset has an invalid format.")

        _countries = data

    return _countries


def get_data_or_error():
    """Load country data and return a model-friendly error when loading fails."""
    try:
        return load_countries(), None
    except httpx.TimeoutException:
        return None, "Request timed out while downloading country data."
    except httpx.HTTPStatusError as exc:
        return None, f"Country data source returned HTTP {exc.response.status_code}."
    except httpx.HTTPError as exc:
        return None, f"Could not connect to the country data source: {exc}"
    except (ValueError, TypeError):
        return None, "Country data could not be decoded or has an invalid format."


@mcp.tool()
def search_countries(query: str, limit: int = 5) -> list[dict]:
    """Search countries by common or official name."""
    if not isinstance(query, str) or not query.strip():
        return [{"error": "query must be a non-empty string."}]

    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 50:
        return [{"error": "limit must be an integer between 1 and 50."}]

    countries, error = get_data_or_error()
    if error:
        return [{"error": error}]

    q = query.strip().casefold()
    if q == "turkey":
        q = "türkiye"
    results = []

    for country in countries:
        name_data = country.get("name") or {}
        common = name_data.get("common", "")
        official = name_data.get("official", "")

        if not isinstance(common, str) or not isinstance(official, str):
            continue

        if q in common.casefold() or q in official.casefold():
            results.append({
                "name": common,
                "capital": (country.get("capital") or [None])[0],
                "region": country.get("region"),
                "subregion": country.get("subregion"),
            })

            if len(results) >= limit:
                break

    return results


@mcp.tool()
def get_country_details(name: str) -> dict:
    """Get a country's currencies, languages, border codes, and flag URL.

    The country can be searched by common name, official name, or cca3 code.
    """
    if not isinstance(name, str) or not name.strip():
        return {"error": "name must be a non-empty string."}

    countries, error = get_data_or_error()
    if error:
        return {"error": error}

    query = name.strip().casefold()
    if query == "turkey":
        query = "türkiye"
    country_match = None

    for country in countries:
        name_data = country.get("name") or {}
        common = name_data.get("common", "")
        official = name_data.get("official", "")
        cca3 = country.get("cca3", "")

        if (
            (isinstance(common, str) and query == common.casefold())
            or (isinstance(official, str) and query == official.casefold())
            or (isinstance(cca3, str) and query == cca3.casefold())
        ):
            country_match = country
            break

    if country_match is None:
        return {"error": f"No country found matching '{name.strip()}'."}

    cca3 = country_match.get("cca3")
    if not isinstance(cca3, str) or not cca3:
        return {"error": "Country data is missing its cca3 code."}

    name_data = country_match.get("name") or {}

    return {
        "name": name_data.get("common"),
        "official_name": name_data.get("official"),
        "cca3": cca3,
        "currencies": country_match.get("currencies") or {},
        "languages": country_match.get("languages") or {},
        "borders": country_match.get("borders") or [],
        "flag_url": FLAG_URL.format(cca3=cca3),
    }


if __name__ == "__main__":
    mcp.run()
