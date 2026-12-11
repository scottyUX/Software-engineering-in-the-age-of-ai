# Data Explorer MCP Server

A `FastMCP` Model Context Protocol (MCP) server over STDIO that wraps the open, no-key **[mledoze/countries](https://github.com/mledoze/countries)** dataset and exposes two hardened tools for searching countries and retrieving country details.

> REST Countries' free v3.1 API was retired in October 2026 and its replacement requires an API key, so this server fetches `countries.json` directly from GitHub on first use, caches it in memory, and handles HTTP, timeout, JSON, and input-validation failures cleanly.

---

## Setup

Create a virtual environment and install dependencies from `requirements.txt` (requires `mcp<2` and `httpx`):

```bash
cd assignments/05-advanced-context-management/starter
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

*(Or with `uv`: `uv venv && uv pip install --python .venv/bin/python -r requirements.txt`.)*

---

## Run (STDIO)

```bash
.venv/bin/python server.py
```

The server communicates over **STDIO** (`stdin`/`stdout`). When launched directly in a terminal, it prints nothing and waits for JSON-RPC messages from an MCP client—that is expected (`Ctrl+C` to stop).

---

## Register in an MCP Client

### Claude Desktop / Antigravity (`mcp_config.json`)
Add under `"mcpServers"` (use absolute paths):

```json
{
  "mcpServers": {
    "data-explorer": {
      "command": "/absolute/path/to/starter/.venv/bin/python",
      "args": [
        "/absolute/path/to/starter/server.py"
      ]
    }
  }
}
```

### VS Code (`.vscode/mcp.json` or User `mcp.json`)
```json
{
  "servers": {
    "data-explorer": {
      "type": "stdio",
      "command": "/absolute/path/to/starter/.venv/bin/python",
      "args": [
        "/absolute/path/to/starter/server.py"
      ]
    }
  }
}
```

After saving, start/reload the server in your client and open an Agent/chat session to call the tools.

---

## Tool Reference

### 1. `search_countries`
Search countries by common or official name (case-insensitive substring match). Returns a compact list of summary records.

- **Parameters:**
  - `query` (`str`, required): Non-empty country name or substring to search for.
  - `limit` (`int`, optional, default `5`): Maximum number of results to return. Must be a positive integer (`>= 1`); values above `50` are clamped to `50`.
- **Example input:**
  ```json
  {
    "query": "Germany",
    "limit": 5
  }
  ```
- **Example output:**
  ```json
  [
    {
      "name": "Germany",
      "capital": "Berlin",
      "region": "Europe",
      "subregion": "Western Europe"
    }
  ]
  ```
- **No matches & error outputs:**
  - No matches: `[]`
  - Empty/whitespace `query`: `[{"error": "query must not be empty"}]`
  - Non-positive or non-integer `limit`: `[{"error": "limit must be a positive integer"}]`
  - Upstream HTTP/timeout/JSON failure: `[{"error": "upstream request failed: ..."}]`

---

### 2. `get_country_details`
Look up detailed metadata for a single country by name (prefers an exact case-insensitive match on common name, official name, or 3-letter `cca3` code; falls back to a unique partial match).

- **Parameters:**
  - `name` (`str`, required): Non-empty country name or 3-letter `cca3` code (e.g., `"Germany"` or `"DEU"`).
- **Example input:**
  ```json
  {
    "name": "Germany"
  }
  ```
- **Example output:**
  ```json
  {
    "name": "Germany",
    "currencies": {
      "EUR": {
        "name": "Euro",
        "symbol": "€"
      }
    },
    "languages": {
      "deu": "German"
    },
    "borders": [
      "AUT",
      "BEL",
      "CZE",
      "DNK",
      "FRA",
      "LUX",
      "NLD",
      "POL",
      "CHE"
    ],
    "flag_url": "https://raw.githubusercontent.com/mledoze/countries/master/data/deu.svg"
  }
  ```
- **Error outputs:**
  - Empty/whitespace `name`: `{"error": "name must not be empty"}`
  - Country not found: `{"error": "country not found: <name>"}`
  - Ambiguous partial match: `{"error": "ambiguous country name '<name>'; matches: ..."}`
  - Upstream HTTP/timeout/JSON failure: `{"error": "upstream request failed: ..."}`

---

## Error Handling & Hardening
- **Input validation:** Rejects empty/whitespace strings and invalid `limit` values (`<= 0`, booleans, non-integers), and caps `search_countries` at `50` results to protect the model's context window.
- **Network & JSON safety:** Enforces a 30-second timeout (`timeout=30`), checks HTTP status codes (`raise_for_status()`), validates that the downloaded JSON is a `list` before caching, and returns structured `{"error": ...}` messages without crashing the STDIO server.
- **Missing fields:** Uses defensive `.get()` lookups so records without `capital`, `borders`, `currencies`, or `languages` never raise `KeyError` or `IndexError`.
