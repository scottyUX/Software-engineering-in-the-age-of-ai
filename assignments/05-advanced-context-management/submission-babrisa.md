# Week 5 Submission: Barış Yıldız

**Project repository:** https://github.com/babrisa/job191-week5
**Writeup:** https://github.com/babrisa/job191-week5/blob/main/writeup.md

## Summary
- `server.py`: `search_countries` hardened, plus new `get_country_details(name)` returning currencies, languages, borders (with names) and flag URL. Lookup is exact name > ISO code > unique substring, and ambiguous names return `candidates`.
- One structured error shape (`invalid_input`, `not_found`, `ambiguous`, `timeout`, `http_error`, `network_error`, `bad_data`). The server never crashes, and failures are not cached.
- Driven from an MCP client (official MCP Python SDK over STDIO, plus a local Ollama agent loop). Transcripts of both tools and forced timeout/HTTP-404/not-found/ambiguous cases are in `transcripts/`.
- 26 offline pytest tests. Also fixed a starter bug: the uppercase flag URL returns 404.
