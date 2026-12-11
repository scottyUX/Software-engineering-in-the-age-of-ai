# Assignment 4 Writeup

## MCP Tool Transcript

The server was started through the MCP STDIO process and its Python tool functions were
checked directly. A successful local mock response showed that both tools return the
required model-friendly shapes:

```text
Agent request: search_countries(query="Japan", limit=5)
Tool result: [{"name":"Japan","capital":"Tokyo","region":"Asia","population":125000000}]

Agent request: get_country_details(name="Japan")
Tool result:
{
  "name": "Japan",
  "currencies": {"JPY": {"name": "Japanese yen", "symbol": "¥"}},
  "languages": {"jpn": "Japanese"},
  "borders": [],
  "flag": "https://example.test/japan.png"
}
```

The mock flag URL above is test-only; live REST Countries data must supply the actual
flag URL.

Additional tool checks produced structured failures:

```text
search_countries(query="   ", limit=5)
→ [{"error":"query must not be empty"}]

search_countries(query="France", limit=0)
→ [{"error":"limit must be between 1 and 50"}]

get_country_details(name="zzzz-no-such-country")
→ {"error":"no country found for 'zzzz-no-such-country'"}

Timeout simulation
→ [{"error":"countries API request timed out"}]
```

The live REST Countries `/v3.1` endpoint was also checked. It is deprecated and now
redirects to a legacy endpoint that returns a deprecation error, so a real production
response could not be claimed in this transcript.

## Error Handling

Both tools use shared validation and HTTP handling. User-provided text is trimmed,
checked for emptiness and unsupported control characters, and bounded. The search limit
is type-checked, bounded from 1 to 50, and `httpx` calls have a 10-second timeout.
HTTP status codes, timeout exceptions, JSON decoding failures, unexpected payload shapes,
404s, and no-result cases are converted into structured results instead of allowing
exceptions to escape.

## What I Learned

MCP tools act as a controlled gateway between an agent and external context: only the
registered tool names, parameters, and returned values are exposed. Strong input
validation and predictable output schemas help an agent use context safely and avoid
passing bad data downstream. HTTP and parsing failures should become structured tool
messages rather than process crashes or raw stack traces. External APIs can change or
become deprecated, so tool implementations must isolate integration assumptions behind
shared error-handling code. MCP registration in the client turns the server process into
usable agent capability while STDIO keeps the transport deliberately local and simple.
