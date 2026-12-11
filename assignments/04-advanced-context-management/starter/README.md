# Data Explorer MCP Server

This project provides a FastMCP server that exposes country data through two tools:
`search_countries` and `get_country_details`. It uses STDIO transport.

## Prerequisites

- Python 3.10 or newer
- An MCP-aware client, such as Claude Desktop or a compatible IDE

## Install

```bash
cd assignments/04-advanced-context-management/starter
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run

The server communicates over STDIO and is normally launched by an MCP client:

```bash
python server.py
```

Do not type tool requests into this process manually; MCP clients send protocol
messages through standard input and receive responses through standard output.

## Register in Claude Desktop

Create or edit Claude Desktop's MCP configuration and add:

```json
{
  "mcpServers": {
    "data-explorer": {
      "command": "/absolute/path/to/your/.venv/bin/python",
      "args": ["/absolute/path/to/assignment-4/starter/server.py"]
    }
  }
}
```

For example, on macOS the `command` may be:
`/Users/your-name/your-repository/.venv/bin/python`.
Restart Claude Desktop after saving the configuration, then confirm that
`data-explorer` appears under the MCP tools.

## Tool Reference

### `search_countries`

Search for countries by name.

Parameters:

- `query` (string, required): country name or partial name
- `limit` (integer, optional, default `5`, range `1-50`)

Example input:

```json
{"query": "united", "limit": 3}
```

Example success shape:

```json
[
  {
    "name": "United Kingdom",
    "capital": "London",
    "region": "Europe",
    "population": 67081234
  }
]
```

No matches return `[]`. Invalid input and upstream failures return a list containing
an object such as `{"error": "query must not be empty"}`.

### `get_country_details`

Retrieve one country's currencies, languages, borders, and flag.

Parameters:

- `name` (string, required): common or official country name

Example input:

```json
{"name": "Japan"}
```

Example success shape:

```json
{
  "name": "Japan",
  "currencies": {
    "JPY": {
      "name": "Japanese yen",
      "symbol": "¥"
    }
  },
  "languages": {
    "jpn": "Japanese"
  },
  "borders": [],
  "flag": "https://flagcdn.com/w320/jp.png"
}
```

No match, invalid input, timeout, HTTP, and response-format failures return a structured
object containing an `error` field.

## Error Cases

The server handles:

- empty or non-string names/queries
- names longer than 100 characters
- control characters
- invalid or out-of-range `limit` values
- HTTP 400, 404, 422, and other upstream errors
- request timeouts
- invalid JSON or unexpected response shapes

## API Status

The original `/v3.1` REST Countries endpoint is deprecated and now returns a legacy
API deprecation response. The server currently preserves the assignment's `/v3.1`
shape and reports upstream failures cleanly. To resume live data calls, migrate to
the REST Countries `/v5` API and provide its required authentication configuration.
