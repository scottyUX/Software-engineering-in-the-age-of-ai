# Week 5 — Data Explorer MCP Server Writeup

## 1. Agent Transcript

> **Note:** Complete the blank `Arguments` / `Response` sections (and the truncated final line) below, and add a successful run calling both `search_countries` and `get_country_details` from your MCP client before submitting.

### Error-Handling Test (from VS Code Copilot MCP client)

**Prompt:**
> Test calling `search_countries` with an empty string and `limit=-1`, and `get_country_details` for `Atlantis`.

- **Tool call:** `my-mcp-server-4e44074a-search_countries`
  - **Arguments:** {"query":"","limit":-1}
  - **Response:** {"error":"query must not be empty"}

- **Tool call:** `my-mcp-server-4e44074a-get_country_details`
  - **Arguments:** {"name":"Atlantis"}
  - **Response:** {"error":"country not found: Atlantis"}

**Final answer:**
- `search_countries("", limit=-1)` returned `{"error":"query must not be empty"}`.
- `get_country_details("Atlantis")` returned `{"error` *(truncated — paste full response)*

### Successful Tool Calls
*search_countries("", limit=-1) returned {"error":"query must not be empty"}.
get_country_details("Atlantis") returned {"error":"country not found: Atlantis"}.

---

## 2. Error Handling

Both tools in `server.py` return structured JSON error objects instead of raising unhandled exceptions that could crash the STDIO server:

- **Input validation:**
  - `search_countries` rejects non-string or empty/whitespace `query` values (`{"error": "query must not be empty"}`) and rejects booleans, non-integers, or `limit <= 0` (`{"error": "limit must be a positive integer"}`). Any `limit > 50` is clamped to `MAX_SEARCH_LIMIT = 50`.
  - `get_country_details` rejects non-string or empty/whitespace `name` values (`{"error": "name must not be empty"}`).
- **Network, HTTP, and JSON failures:**
  - `load_countries()` enforces `timeout=30`, follows redirects, checks HTTP status codes with `resp.raise_for_status()`, and verifies `resp.json()` returns a `list` before caching `_countries` in memory.
  - A shared `_load_countries_or_error()` helper catches `(httpx.HTTPError, ValueError)` and returns `"upstream request failed: ..."` cleanly without poisoning the cache.
- **No-result, ambiguous, and missing-field cases:**
  - `search_countries` returns `[]` when no countries match and uses safe `.get()` lookups for optional fields like `capital`.
  - `get_country_details` prefers exact case-insensitive matches (common name, official name, or `cca3`), returns `{"error": "country not found: ..."}` when nothing matches, lists up to 5 candidates when a partial match is ambiguous, and safely defaults missing `currencies`, `languages`, `borders`, or `cca3` fields.

---

## 3. What I Learned

Building this MCP server showed me that exposing external data through tools is really context engineering: separating a lightweight search tool (`search_countries`) from a single-country lookup (`get_country_details`), capping results (`MAX_SEARCH_LIMIT = 50`), and returning a `flag_url` instead of raw file contents keeps irrelevant tokens out of the model's context window. I also saw that a tool's type signature, defaults, and docstring directly guide how the agent invokes it, while returning structured `{"error": ...}` messages instead of crashing lets the model recover from bad inputs or network failures on its own. Finally, lazy-loading and caching `countries.json` only on the first tool call keeps STDIO startup fast and ensures the MCP server only pulls data into runtime memory when the agent actually needs it.
