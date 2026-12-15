# Week 5 — Data Explorer MCP Server: Write-up

**Student:** Gizem Sel
**Date:** 2026-12-09
**Environment:** macOS (Apple Silicon M2), Python 3.14.4, mcp 1.30.0, httpx 0.29.0

## 1. What I built

`server.py` is a FastMCP server over STDIO with two tools on top of the mledoze/countries
dataset:

- **`search_countries(query, limit=5)`**: the starter's worked example. Its return shape
  (`[{name, capital, region, subregion}]`, `[]` for no match, `[{"error": ...}]` on
  failure) is unchanged. I hardened its input validation and failure handling.
- **`get_country_details(name)`**: the new tool. It returns `name`, `official_name`,
  `cca3`, `currencies`, `languages`, `borders` (each neighbour as `{code, name}`) and
  `flag_url`.

The data is still fetched once over HTTPS from the same GitHub URL and cached in memory.
There is no API key and no new runtime dependency.

## 2. Registering the server with an MCP client

I registered the server in Claude Code at local scope, using the absolute path of the
project's virtual-environment interpreter:

```text
$ claude mcp add data-explorer --scope local -- \
    /ABSOLUTE/PATH/TO/starter/.venv/bin/python \
    /ABSOLUTE/PATH/TO/starter/server.py
Added stdio MCP server data-explorer with command: .../starter/.venv/bin/python .../starter/server.py to local config

$ claude mcp get data-explorer
data-explorer:
  Scope: Local config (private to you in this project)
  Status: ✔ Connected
  Type: stdio
```

## 3. Transcripts: an agent calling both tools

Each transcript below is a real Claude Code session (model `claude-opus-5-5`), run
without interaction with
`claude -p "<prompt>" --allowedTools mcp__data-explorer__search_countries mcp__data-explorer__get_country_details --output-format stream-json --verbose`.
Every tool call, argument and tool result below is copied unedited from the session's
JSON event log. I only converted the log to Markdown. In each session's init event,
`data-explorer` reported `connected` and listed both tools.

The first call in every session is `ToolSearch`. That's Claude Code loading the schemas
of the MCP tools, which it defers until needed. It isn't a call to my server.

### Transcript 1: Search, then details (happy path)

**Prompt:** *"Using only the data-explorer MCP tools: which countries have 'guinea' in
their name? Then pick Guinea-Bissau and tell me its currencies, languages, neighbouring
countries, and flag URL."*

**Tool call →** `ToolSearch`
```json
{"query": "select:mcp__data-explorer__search_countries,mcp__data-explorer__get_country_details"}
```

**Tool result ←**
```json

```

**Tool call →** `mcp__data-explorer__search_countries`
```json
{"query": "guinea", "limit": 50}
```

**Tool result ←**
```json
{"result":[{"name":"Guinea","capital":"Conakry","region":"Africa","subregion":"Western Africa"},{"name":"Guinea-Bissau","capital":"Bissau","region":"Africa","subregion":"Western Africa"},{"name":"Equatorial Guinea","capital":"Ciudad de la Paz","region":"Africa","subregion":"Middle Africa"},{"name":"Papua New Guinea","capital":"Port Moresby","region":"Oceania","subregion":"Melanesia"}]}
```

**Tool call →** `mcp__data-explorer__get_country_details`
```json
{"name": "Guinea-Bissau"}
```

**Tool result ←**
```json
{"name":"Guinea-Bissau","official_name":"Republic of Guinea-Bissau","cca3":"GNB","currencies":[{"code":"XOF","name":"West African CFA franc","symbol":"Fr"}],"languages":[{"code":"por","name":"Portuguese"},{"code":"pov","name":"Upper Guinea Creole"}],"borders":[{"code":"GIN","name":"Guinea"},{"code":"SEN","name":"Senegal"}],"flag_url":"https://raw.githubusercontent.com/mledoze/countries/master/data/gnb.svg"}
```

**Assistant:** The data-explorer search for "guinea" found 4 countries:

| Country | Capital | Region / Subregion |
|---|---|---|
| Guinea | Conakry | Africa / Western Africa |
| Guinea-Bissau | Bissau | Africa / Western Africa |
| Equatorial Guinea | Ciudad de la Paz | Africa / Middle Africa |
| Papua New Guinea | Port Moresby | Oceania / Melanesia |

## Guinea-Bissau (Republic of Guinea-Bissau, GNB)

- **Currency:** West African CFA franc (XOF, symbol "Fr")
- **Languages:** Portuguese (por) and Upper Guinea Creole (pov)
- **Neighbouring countries:** Guinea (GIN) and Senegal (SEN)
- **Flag URL:** https://raw.githubusercontent.com/mledoze/countries/master/data/gnb.svg

### Transcript 2: Error handling with bad input

**Prompt:** *"Using only the data-explorer MCP tools, test their error handling. Make
exactly these five calls, one at a time, and after each one report what the tool
returned: (1) search_countries with query "   " (spaces only), (2) search_countries with
query "land" and limit 0, (3) get_country_details with name "Atlantis", (4)
get_country_details with name "united", (5) get_country_details with name "" (empty
string)."*

**Tool call →** `ToolSearch`
```json
{"query": "select:mcp__data-explorer__search_countries,mcp__data-explorer__get_country_details"}
```

**Tool result ←**
```json

```

**Assistant:** Call 1:

**Tool call →** `mcp__data-explorer__search_countries`
```json
{"query": "   "}
```

**Tool result ←**
```json
{"result":[{"error":"query must not be empty"}]}
```

**Assistant:** Call 1 returned `[{"error": "query must not be empty"}]`. The tool treated a spaces-only query as empty.

Call 2:

**Tool call →** `mcp__data-explorer__search_countries`
```json
{"query": "land", "limit": 0}
```

**Tool result ←**
```json
{"result":[{"error":"limit must be between 1 and 50, got 0"}]}
```

**Assistant:** Call 2 returned `[{"error": "limit must be between 1 and 50, got 0"}]`.

Call 3:

**Tool call →** `mcp__data-explorer__get_country_details`
```json
{"name": "Atlantis"}
```

**Tool result ←**
```json
{"error":"no country found matching 'Atlantis'","hint":"use search_countries to find the exact country name"}
```

**Assistant:** Call 3 returned `{"error": "no country found matching 'Atlantis'", "hint": "use search_countries to find the exact country name"}`.

Call 4:

**Tool call →** `mcp__data-explorer__get_country_details`
```json
{"name": "united"}
```

**Tool result ←**
```json
{"error":"'united' matches 7 countries; call again with one of the candidates","candidates":["United Arab Emirates","United Kingdom","Mexico","Tanzania","United States Minor Outlying Islands","United States","United States Virgin Islands"]}
```

**Tool call →** `mcp__data-explorer__get_country_details`
```json
{"name": ""}
```

**Tool result ←**
```json
{"error":"name must not be empty"}
```

**Assistant:** Call 5 returned `{"error": "name must not be empty"}`.

## Results

| # | Call | Returned |
|---|------|----------|
| 1 | `search_countries(query="   ")` | `[{"error": "query must not be empty"}]` |
| 2 | `search_countries(query="land", limit=0)` | `[{"error": "limit must be between 1 and 50, got 0"}]` |
| 3 | `get_country_details(name="Atlantis")` | `{"error": "no country found matching 'Atlantis'", "hint": "use search_countries to find the exact country name"}` |
| 4 | `get_country_details(name="united")` | `{"error": "'united' matches 7 countries; call again with one of the candidates", "candidates": [7 names]}` |
| 5 | `get_country_details(name="")` | `{"error": "name must not be empty"}` |

All five returned a structured error that matches what each tool's description says it does. None of them crashed or returned an empty result with no explanation.

- **Call 1:** The spaces-only query was trimmed and rejected as empty. It was not treated as a search that matches every country.
- **Call 2:** The limit check rejected 0, and the message includes the bad value.
- **Call 3:** When nothing matched, the tool added a `hint` pointing to `search_countries`.
- **Call 4:** For an ambiguous name, the tool listed the candidates to retry with instead of picking one. The list includes Mexico and Tanzania, whose names don't contain "united"; they probably matched on official names ("United Mexican States", "United Republic of Tanzania").
- **Calls 1 and 5:** The two tools word their "must not be empty" errors the same way.

One difference in format: `search_countries` wraps its error in a list (`[{"error": ...}]`) and `get_country_details` returns a plain object. That's what each description says, but a caller has to handle the two shapes separately.

### Transcript 3: A multi-step question

**Prompt:** *"Using only the data-explorer MCP tools: which countries border Germany, and
which of those neighbours do not use the Euro?"*

The agent used the `code` field of each border entry to look up every neighbour by its
ISO code, which `get_country_details` accepts as an exact match.

**Tool call →** `ToolSearch`
```json
{"query": "select:mcp__data-explorer__get_country_details,mcp__data-explorer__search_countries"}
```

**Tool result ←**
```json

```

**Tool call →** `mcp__data-explorer__get_country_details`
```json
{"name": "Germany"}
```

**Tool result ←**
```json
{"name":"Germany","official_name":"Federal Republic of Germany","cca3":"DEU","currencies":[{"code":"EUR","name":"Euro","symbol":"€"}],"languages":[{"code":"deu","name":"German"}],"borders":[{"code":"AUT","name":"Austria"},{"code":"BEL","name":"Belgium"},{"code":"CZE","name":"Czechia"},{"code":"DNK","name":"Denmark"},{"code":"FRA","name":"France"},{"code":"LUX","name":"Luxembourg"},{"code":"NLD","name":"Netherlands"},{"code":"POL","name":"Poland"},{"code":"CHE","name":"Switzerland"}],"flag_url":"https://raw.githubusercontent.com/mledoze/countries/master/data/deu.svg"}
```

**Tool call →** `mcp__data-explorer__get_country_details`
```json
{"name": "AUT"}
```

**Tool result ←**
```json
{"name":"Austria","official_name":"Republic of Austria","cca3":"AUT","currencies":[{"code":"EUR","name":"Euro","symbol":"€"}],"languages":[{"code":"bar","name":"Austro-Bavarian German"}],"borders":[{"code":"CZE","name":"Czechia"},{"code":"DEU","name":"Germany"},{"code":"HUN","name":"Hungary"},{"code":"ITA","name":"Italy"},{"code":"LIE","name":"Liechtenstein"},{"code":"SVK","name":"Slovakia"},{"code":"SVN","name":"Slovenia"},{"code":"CHE","name":"Switzerland"}],"flag_url":"https://raw.githubusercontent.com/mledoze/countries/master/data/aut.svg"}
```

**Tool call →** `mcp__data-explorer__get_country_details`
```json
{"name": "BEL"}
```

**Tool result ←**
```json
{"name":"Belgium","official_name":"Kingdom of Belgium","cca3":"BEL","currencies":[{"code":"EUR","name":"Euro","symbol":"€"}],"languages":[{"code":"deu","name":"German"},{"code":"fra","name":"French"},{"code":"nld","name":"Dutch"}],"borders":[{"code":"FRA","name":"France"},{"code":"DEU","name":"Germany"},{"code":"LUX","name":"Luxembourg"},{"code":"NLD","name":"Netherlands"}],"flag_url":"https://raw.githubusercontent.com/mledoze/countries/master/data/bel.svg"}
```

**Tool call →** `mcp__data-explorer__get_country_details`
```json
{"name": "CZE"}
```

**Tool result ←**
```json
{"name":"Czechia","official_name":"Czech Republic","cca3":"CZE","currencies":[{"code":"CZK","name":"Czech koruna","symbol":"Kč"}],"languages":[{"code":"ces","name":"Czech"},{"code":"slk","name":"Slovak"}],"borders":[{"code":"AUT","name":"Austria"},{"code":"DEU","name":"Germany"},{"code":"POL","name":"Poland"},{"code":"SVK","name":"Slovakia"}],"flag_url":"https://raw.githubusercontent.com/mledoze/countries/master/data/cze.svg"}
```

**Tool call →** `mcp__data-explorer__get_country_details`
```json
{"name": "DNK"}
```

**Tool result ←**
```json
{"name":"Denmark","official_name":"Kingdom of Denmark","cca3":"DNK","currencies":[{"code":"DKK","name":"Danish krone","symbol":"kr"}],"languages":[{"code":"dan","name":"Danish"}],"borders":[{"code":"DEU","name":"Germany"}],"flag_url":"https://raw.githubusercontent.com/mledoze/countries/master/data/dnk.svg"}
```

**Tool call →** `mcp__data-explorer__get_country_details`
```json
{"name": "FRA"}
```

**Tool result ←**
```json
{"name":"France","official_name":"French Republic","cca3":"FRA","currencies":[{"code":"EUR","name":"Euro","symbol":"€"}],"languages":[{"code":"fra","name":"French"}],"borders":[{"code":"AND","name":"Andorra"},{"code":"BEL","name":"Belgium"},{"code":"DEU","name":"Germany"},{"code":"ITA","name":"Italy"},{"code":"LUX","name":"Luxembourg"},{"code":"MCO","name":"Monaco"},{"code":"ESP","name":"Spain"},{"code":"CHE","name":"Switzerland"}],"flag_url":"https://raw.githubusercontent.com/mledoze/countries/master/data/fra.svg"}
```

**Tool call →** `mcp__data-explorer__get_country_details`
```json
{"name": "LUX"}
```

**Tool result ←**
```json
{"name":"Luxembourg","official_name":"Grand Duchy of Luxembourg","cca3":"LUX","currencies":[{"code":"EUR","name":"Euro","symbol":"€"}],"languages":[{"code":"deu","name":"German"},{"code":"fra","name":"French"},{"code":"ltz","name":"Luxembourgish"}],"borders":[{"code":"BEL","name":"Belgium"},{"code":"FRA","name":"France"},{"code":"DEU","name":"Germany"}],"flag_url":"https://raw.githubusercontent.com/mledoze/countries/master/data/lux.svg"}
```

**Tool call →** `mcp__data-explorer__get_country_details`
```json
{"name": "NLD"}
```

**Tool result ←**
```json
{"name":"Netherlands","official_name":"Kingdom of the Netherlands","cca3":"NLD","currencies":[{"code":"EUR","name":"Euro","symbol":"€"}],"languages":[{"code":"nld","name":"Dutch"}],"borders":[{"code":"BEL","name":"Belgium"},{"code":"DEU","name":"Germany"}],"flag_url":"https://raw.githubusercontent.com/mledoze/countries/master/data/nld.svg"}
```

**Tool call →** `mcp__data-explorer__get_country_details`
```json
{"name": "POL"}
```

**Tool result ←**
```json
{"name":"Poland","official_name":"Republic of Poland","cca3":"POL","currencies":[{"code":"PLN","name":"Polish złoty","symbol":"zł"}],"languages":[{"code":"pol","name":"Polish"}],"borders":[{"code":"BLR","name":"Belarus"},{"code":"CZE","name":"Czechia"},{"code":"DEU","name":"Germany"},{"code":"LTU","name":"Lithuania"},{"code":"RUS","name":"Russia"},{"code":"SVK","name":"Slovakia"},{"code":"UKR","name":"Ukraine"}],"flag_url":"https://raw.githubusercontent.com/mledoze/countries/master/data/pol.svg"}
```

**Tool call →** `mcp__data-explorer__get_country_details`
```json
{"name": "CHE"}
```

**Tool result ←**
```json
{"name":"Switzerland","official_name":"Swiss Confederation","cca3":"CHE","currencies":[{"code":"CHF","name":"Swiss franc","symbol":"Fr."}],"languages":[{"code":"fra","name":"French"},{"code":"gsw","name":"Swiss German"},{"code":"ita","name":"Italian"},{"code":"roh","name":"Romansh"}],"borders":[{"code":"AUT","name":"Austria"},{"code":"FRA","name":"France"},{"code":"ITA","name":"Italy"},{"code":"LIE","name":"Liechtenstein"},{"code":"DEU","name":"Germany"}],"flag_url":"https://raw.githubusercontent.com/mledoze/countries/master/data/che.svg"}
```

**Assistant:** The data-explorer tools list nine countries bordering Germany. Four of them don't use the Euro: Czechia, Denmark, Poland and Switzerland.

| Neighbour | Currency | Uses the Euro? |
|---|---|---|
| Austria | EUR (Euro) | Yes |
| Belgium | EUR (Euro) | Yes |
| **Czechia** | **CZK (Czech koruna)** | **No** |
| **Denmark** | **DKK (Danish krone)** | **No** |
| France | EUR (Euro) | Yes |
| Luxembourg | EUR (Euro) | Yes |
| Netherlands | EUR (Euro) | Yes |
| **Poland** | **PLN (Polish złoty)** | **No** |
| **Switzerland** | **CHF (Swiss franc)** | **No** |

I got the list of neighbours with `get_country_details("Germany")`, then called `get_country_details` once for each neighbour to get its currency.

## 4. How I handled errors

**Principle:** an expected failure is data, not an exception. Every failure becomes a
short, structured `{"error": "..."}` that tells the agent what went wrong and, where it
helps, what to do next. The server process never crashes.

| Failure | How it's handled |
|---|---|
| Empty or whitespace-only input | Trimmed first, then rejected: `query must not be empty` / `name must not be empty`. Checked **before** any network call. |
| Invalid input | Non-string or over 100 characters: rejected with a clear message. |
| Invalid `limit` | Must be an integer from 1 to 50. The original code accepted `limit=0` (silently returned `[]`) and `limit=-1` (silently dropped the last match). |
| Wrongly typed arguments from a client | I annotated the parameters with pydantic `Strict()`. Without it, FastMCP converted `limit: true` to `1` and `"5"` to `5` without saying anything. I found this by probing the server. Now these calls get an MCP `isError` result naming the field. |
| No result | `search_countries` returns `[]`, which isn't an error. |
| Country not found | `get_country_details` returns an error with a `hint` to use `search_countries`. |
| Ambiguous name | `get_country_details` returns `candidates` to retry with. |
| HTTP 4xx/5xx | `the country data source returned HTTP <code>; try again later` |
| Connection error | `could not connect to the country data source (ConnectError); …` |
| Timeout (30 s) | `the country data source timed out after 30s; try again later`. `httpx.TimeoutException` is caught before `RequestError`, its parent class, so timeouts get their own message. |
| Invalid JSON / non-list JSON | `returned invalid JSON` / `returned an unexpected format (expected a list)` |
| Malformed records | Skipped when the dataset loads, so one bad record can't crash a tool. |

**Other details:**
- `load_countries()` turns every httpx and JSON failure into a single `DataSourceError`
  whose message is safe to show an agent. Raw exception text such as URLs and stack
  traces is not passed on.
- A failed download is not cached, so the next call retries.
- Nothing is printed to stdout, which carries the STDIO protocol; httpx logs go to stderr.

**What testing found:**
- **A starter bug.** The flag URL template formatted the upper-case `cca3` code
  (`DEU.svg`), which returns **HTTP 404**. The files in the dataset are lower-case
  (`deu.svg`, HTTP 200). The tool now lower-cases the code, and the live test checks the
  flag URL returns 200.
- **A problem the agent found itself.** In an earlier run of Transcript 2, the
  ambiguous-name error for `"united"` said *"matches 7 countries"* but listed only 5
  candidates, with no note that the list was cut. The agent pointed out that *United
  States*, the most likely intended country, was one of the two missing. I raised the
  cap to 10 and made the message say `(showing N of M; …)` whenever the list is
  truncated. Transcript 2 above is the re-run after that fix.
- **A design choice the agent noted.** `search_countries` returns errors inside a list
  while `get_country_details` returns an object. That is deliberate: I kept the
  starter's list shape for `search_countries`, and each tool's description documents
  its own shape.

**Failures I didn't trigger live.** Timeouts, HTTP errors, connection errors and invalid
JSON can't be produced on demand against the real GitHub URL, so they are tested with a
mocked `httpx.get` in `test_server.py`. Each failure is checked against both tools.

### Test results

`.venv/bin/python -m unittest -v`: offline, with the network mocked.

```text
test_both_tools_return_structured_errors (test_server.DataSourceFailureTests.test_both_tools_return_structured_errors) ... ok
test_failure_is_not_cached_and_next_call_retries (test_server.DataSourceFailureTests.test_failure_is_not_cached_and_next_call_retries) ... ok
test_fetch_uses_https_timeout_and_redirects (test_server.DataSourceFailureTests.test_fetch_uses_https_timeout_and_redirects) ... ok
test_success_is_cached (test_server.DataSourceFailureTests.test_success_is_cached) ... ok
test_ambiguous_partial_match_lists_all_candidates (test_server.GetCountryDetailsTests.test_ambiguous_partial_match_lists_all_candidates) ... ok
test_country_not_found (test_server.GetCountryDetailsTests.test_country_not_found) ... ok
test_country_without_currencies_languages_or_borders (test_server.GetCountryDetailsTests.test_country_without_currencies_languages_or_borders) ... ok
test_empty_and_whitespace_name (test_server.GetCountryDetailsTests.test_empty_and_whitespace_name) ... ok
test_exact_match_wins_over_partial (test_server.GetCountryDetailsTests.test_exact_match_wins_over_partial) ... ok
test_flag_url_uses_lowercase_code (test_server.GetCountryDetailsTests.test_flag_url_uses_lowercase_code) ... ok
test_invalid_name_type_and_length (test_server.GetCountryDetailsTests.test_invalid_name_type_and_length) ... ok
test_island_has_no_borders (test_server.GetCountryDetailsTests.test_island_has_no_borders) ... ok
test_lookup_by_official_name_codes_and_alt_spelling (test_server.GetCountryDetailsTests.test_lookup_by_official_name_codes_and_alt_spelling) ... ok
test_returns_full_details (test_server.GetCountryDetailsTests.test_returns_full_details) ... ok
test_truncated_candidates_say_so (test_server.GetCountryDetailsTests.test_truncated_candidates_say_so) ... ok
test_unique_partial_match (test_server.GetCountryDetailsTests.test_unique_partial_match) ... ok
test_unknown_border_code_falls_back_to_code (test_server.GetCountryDetailsTests.test_unknown_border_code_falls_back_to_code) ... ok
test_real_dataset (test_server.LiveSmokeTest.test_real_dataset) ... skipped 'set RUN_LIVE_TESTS=1 to run'
test_both_tools_are_registered_with_schemas (test_server.McpProtocolTests.test_both_tools_are_registered_with_schemas) ... ok
test_call_tool_returns_structured_content (test_server.McpProtocolTests.test_call_tool_returns_structured_content) ... ok
test_wrong_argument_types_are_rejected_not_coerced (test_server.McpProtocolTests.test_wrong_argument_types_are_rejected_not_coerced) ... ok
test_empty_query (test_server.SearchCountriesTests.test_empty_query) ... ok
test_invalid_input_does_not_touch_network (test_server.SearchCountriesTests.test_invalid_input_does_not_touch_network) ... ok
test_invalid_limits (test_server.SearchCountriesTests.test_invalid_limits) ... ok
test_matches_official_name_case_insensitively (test_server.SearchCountriesTests.test_matches_official_name_case_insensitively) ... ok
test_missing_capital_is_none (test_server.SearchCountriesTests.test_missing_capital_is_none) ... ok
test_no_match_returns_empty_list (test_server.SearchCountriesTests.test_no_match_returns_empty_list) ... ok
test_non_string_query (test_server.SearchCountriesTests.test_non_string_query) ... ok
test_query_too_long (test_server.SearchCountriesTests.test_query_too_long) ... ok
test_respects_limit (test_server.SearchCountriesTests.test_respects_limit) ... ok
test_returns_name_capital_region_subregion (test_server.SearchCountriesTests.test_returns_name_capital_region_subregion) ... ok
test_whitespace_only_query (test_server.SearchCountriesTests.test_whitespace_only_query) ... ok

----------------------------------------------------------------------
Ran 32 tests in 0.013s

OK (skipped=1)
```

`RUN_LIVE_TESTS=1 .venv/bin/python -m unittest -v`: the same suite plus the live test
against GitHub, which also checks that the flag URL returns HTTP 200.

```text
(the other 31 tests: ... ok, as above)
test_real_dataset (test_server.LiveSmokeTest.test_real_dataset) ... HTTP Request: GET https://raw.githubusercontent.com/mledoze/countries/master/countries.json "HTTP/1.1 200 OK"
HTTP Request: HEAD https://raw.githubusercontent.com/mledoze/countries/master/data/deu.svg "HTTP/1.1 200 OK"
ok
----------------------------------------------------------------------
Ran 32 tests in 0.397s

OK
```

## 5. What I learned

<!-- Draft reflection: revise it into your own words before submitting. -->
An MCP server is how I decide what an agent can see and do. The agent can reach the
country data only through two narrow, typed tools, and the docstrings, parameter
descriptions and return shapes I wrote are the whole of what it knows about them. I
learned that error messages are part of that context too. A clear `"limit must be
between 1 and 50, got 0"` or a `candidates` list lets the agent fix its own call, while
a raw stack trace or a silently coerced argument would mislead it. The agent's own
feedback showed this: a truncated candidate list with no note that it was truncated hid
the answer it most likely needed. Keeping answers small and structured, such as
`{code, name}` pairs for borders instead of the full 250-country dataset, gives the
model exactly the context it needs and nothing that wastes its context window.
