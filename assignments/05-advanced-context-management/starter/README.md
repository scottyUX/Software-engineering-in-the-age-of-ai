# Data Explorer — MCP Server

An MCP (Model Context Protocol) server built with `FastMCP`. It exposes the open, no-key
**[mledoze/countries](https://github.com/mledoze/countries)** dataset (the data REST
Countries was built on) to an AI agent as two tools:

| Tool | Purpose |
|---|---|
| `search_countries(query, limit=5)` | Find countries whose name contains a text fragment. |
| `get_country_details(name)` | Currencies, languages, bordering countries, and flag URL of one country. |

- **Transport:** STDIO only. There's no HTTP server, hosting or auth.
- **Data:** one JSON file downloaded over HTTPS from GitHub on the first tool call and
  cached in memory for the rest of the process. No API key is needed.
- **Errors:** bad input, no results, HTTP errors, connection errors, timeouts and invalid
  JSON all come back as structured error objects. An expected failure never crashes the
  server.

> REST Countries' free v3.1 API was retired in October 2026 and its replacement needs an
> API key, so this server fetches the dataset directly from GitHub instead.

## Requirements
- Python 3.10+ (developed and tested with Python 3.14.4 on macOS, Apple Silicon)
- `mcp<2` (tested with 1.30.0) and `httpx` (tested with 0.29.0); see `requirements.txt`
- [Claude Code](https://docs.claude.com/en/docs/claude-code) or another MCP client

## Install
```bash
cd assignments/05-advanced-context-management/starter
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run (STDIO)
```bash
.venv/bin/python server.py
```
The server speaks MCP over stdin/stdout. It prints nothing and waits for a client, which
is normal; press `Ctrl+C` to stop it. In everyday use you don't start it yourself: the
MCP client starts it as a subprocess. Logs go to stderr, because stdout carries the
protocol.

## Register the server in an MCP client

Use **absolute paths** for both the virtual environment's Python and `server.py`. The
client starts the process from its own working directory and without your shell's
activated venv, so a bare `python` would pick up a different interpreter, one without
`mcp` installed.

### Claude Code (used for this assignment)
```bash
claude mcp add data-explorer --scope local -- \
  /ABSOLUTE/PATH/TO/starter/.venv/bin/python \
  /ABSOLUTE/PATH/TO/starter/server.py

claude mcp list            # data-explorer: ... - ✔ Connected
claude mcp get data-explorer
```
`--scope local` stores the entry in `~/.claude.json`, so it stays private to you and no
config file containing your local paths is added to the repository. Start a new Claude
Code session after registering; the tools then appear as
`mcp__data-explorer__search_countries` and `mcp__data-explorer__get_country_details`.
To remove the server: `claude mcp remove data-explorer -s local`.

### Claude Desktop (alternative)
Add this to `~/Library/Application Support/Claude/claude_desktop_config.json` and restart
Claude Desktop:
```json
{
  "mcpServers": {
    "data-explorer": {
      "command": "/ABSOLUTE/PATH/TO/starter/.venv/bin/python",
      "args": ["/ABSOLUTE/PATH/TO/starter/server.py"]
    }
  }
}
```

## Run the tests
```bash
.venv/bin/python -m unittest -v                      # 31 offline tests (network mocked)
RUN_LIVE_TESTS=1 .venv/bin/python -m unittest -v     # + 1 live test against GitHub
```
The tests use only the standard library (`unittest`, `unittest.mock`). The network is
replaced with a mock, so successful calls, bad input, no-result cases, HTTP 404 and 500,
connection errors, timeouts, invalid JSON and caching are all tested without network
access.

---

## Tool reference

Every response is JSON. A client receives it both as text and as MCP
`structuredContent`. `search_countries` returns a list, which FastMCP wraps as
`{"result": [...]}` in `structuredContent`. `get_country_details` returns an object.

### `search_countries`

Search countries by name. The match is a case-insensitive substring of the country's
common **or** official name, so `"united"` also finds Mexico ("United Mexican States").

| Parameter | Type | Required | Rules |
|---|---|---|---|
| `query` | string | yes | Leading and trailing spaces are trimmed. Must not be empty or whitespace-only. At most 100 characters. |
| `limit` | integer | no (default `5`) | From 1 to 50. Must be a real integer: `true`, `"5"` and `2.5` are rejected, not converted. |

**Returns:** a list of `{name, capital, region, subregion}`. `capital` is `null` when a
territory has none.
- An **empty list `[]`** means nothing matched; that isn't an error.
- On failure the list holds a single object: `[{"error": "<message>"}]`.

**Example — success**
```json
// input
{"query": "guinea", "limit": 50}
// output
[
  {"name": "Guinea", "capital": "Conakry", "region": "Africa", "subregion": "Western Africa"},
  {"name": "Guinea-Bissau", "capital": "Bissau", "region": "Africa", "subregion": "Western Africa"},
  {"name": "Equatorial Guinea", "capital": "Ciudad de la Paz", "region": "Africa", "subregion": "Middle Africa"},
  {"name": "Papua New Guinea", "capital": "Port Moresby", "region": "Oceania", "subregion": "Melanesia"}
]
```

**Example — no match**
```json
{"query": "atlantis"}   →   []
```

**Example — invalid input**
```json
{"query": "   "}                  →   [{"error": "query must not be empty"}]
{"query": "land", "limit": 0}     →   [{"error": "limit must be between 1 and 50, got 0"}]
```

### `get_country_details`

Get the currencies, languages, bordering countries and flag URL of **one** country.

| Parameter | Type | Required | Rules |
|---|---|---|---|
| `name` | string | yes | Case-insensitive. Leading and trailing spaces are trimmed. Must not be empty. At most 100 characters. |

**How `name` is matched:**
1. **Exact match** on the common name ("Germany"), the official name ("Federal Republic of
   Germany"), the ISO 3166 alpha-2 or alpha-3 code ("DE", "DEU"), or a listed alternative
   spelling ("USA", "UK", "Bundesrepublik Deutschland"). An exact match always wins, so
   "Guinea" returns Guinea, not Guinea-Bissau.
2. Otherwise, a **substring match** on the common or official name:
   - if exactly one country matches, it's returned ("bissau" → Guinea-Bissau);
   - if several match, you get an *ambiguous* error that lists `candidates`;
   - if none match, you get a *not found* error.

**Returns**

| Field | Type | Notes |
|---|---|---|
| `name` | string | Common name |
| `official_name` | string | Official name |
| `cca3` | string | ISO 3166-1 alpha-3 code |
| `currencies` | list of `{code, name, symbol}` | `[]` if the country has none (e.g. Antarctica) |
| `languages` | list of `{code, name}` | `[]` if the country has none |
| `borders` | list of `{code, name}` | Neighbours, with names looked up in the same dataset; `[]` for island nations |
| `flag_url` | string | SVG flag from the dataset repository |

**Example — success**
```json
// input
{"name": "Guinea-Bissau"}
// output
{
  "name": "Guinea-Bissau",
  "official_name": "Republic of Guinea-Bissau",
  "cca3": "GNB",
  "currencies": [{"code": "XOF", "name": "West African CFA franc", "symbol": "Fr"}],
  "languages": [{"code": "por", "name": "Portuguese"}, {"code": "pov", "name": "Upper Guinea Creole"}],
  "borders": [{"code": "GIN", "name": "Guinea"}, {"code": "SEN", "name": "Senegal"}],
  "flag_url": "https://raw.githubusercontent.com/mledoze/countries/master/data/gnb.svg"
}
```

**Example — not found**
```json
{"name": "Atlantis"}
→ {"error": "no country found matching 'Atlantis'",
   "hint": "use search_countries to find the exact country name"}
```

**Example — ambiguous**
```json
{"name": "united"}
→ {"error": "'united' matches 7 countries; call again with one of the candidates",
   "candidates": ["United Arab Emirates", "United Kingdom", "Mexico", "Tanzania",
                  "United States Minor Outlying Islands", "United States",
                  "United States Virgin Islands"]}
```
At most 10 candidates are listed. If there are more, the message says so, e.g.
`"(showing 10 of 23; or use search_countries)"`.

**Example — invalid input**
```json
{"name": ""}   →   {"error": "name must not be empty"}
```

### Errors shared by both tools

| Situation | `error` message |
|---|---|
| Request times out (30 s) | `the country data source timed out after 30s; try again later` |
| HTTP error status | `the country data source returned HTTP 503; try again later` (actual code) |
| DNS or connection failure | `could not connect to the country data source (ConnectError); check the network connection and try again` |
| Response isn't JSON | `the country data source returned invalid JSON` |
| JSON isn't a list | `the country data source returned an unexpected format (expected a list)` |

A failed download is **not** cached, so the next call tries again. Malformed records in
the dataset are skipped.

Wrongly typed arguments (e.g. `"limit": "5"`, `"query": 123`, or a missing `query`) are
rejected by FastMCP's argument validation before the tool runs. The client gets an MCP
error result (`isError: true`) that names the field, and the server keeps running.

## Files
| File | Contents |
|---|---|
| `server.py` | The MCP server and both tools |
| `test_server.py` | Unit tests (`unittest`) |
| `requirements.txt` | Runtime dependencies |
| `writeup.md` | Agent transcripts, error-handling notes, reflection |
