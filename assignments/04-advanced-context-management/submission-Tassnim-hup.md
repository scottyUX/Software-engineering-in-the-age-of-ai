# Week 5 Submission — Tassnim-hup

**Name:** Tassnim ghellab
**ID:** 2309115423
**GitHub:** Tassnim-hup

**Project repository:** https://github.com/Tassnim-hup/ai-week05-mcp-server

## Summary
- **MCP server** (`server.py`): the Data Explorer server, exposing `search_countries` and a new `get_country_details` tool.
- **Hardening:** `get_country_details` returns structured errors for unknown countries and invalid input, instead of raising raw exceptions.
- **Tests:** `test_server.py`, 18 pytest tests passing. They cover success and failure cases for both tools.
- **MCP client:** `client_demo.py` connects to the server over stdio and calls the tools.
- **Transcript:** `transcript.txt`, the recorded output of running the client against the server.
- **Writeup:** `writeup.md` in the project repo.

## Verification
- `pytest` in the project repo: 18 passed.
- `client_demo.py` run against the local server; output saved in `transcript.txt`.
