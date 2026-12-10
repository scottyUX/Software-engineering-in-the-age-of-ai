# AGENTS.md

## What This Application Does
- Given a URL, it encodes it to a short code and stores it in SQLite.
- The user can then add that path (e.g., `/b`) to the server's URL.
- Sends the user to the original URL without having to type the entire website.
- Tech stack: FastAPI + Python + SQLite (`POST /shorten` and `GET /{code}`).

## Important Files
- `main.py` — DB initialization, DB connection, URL encoding, and FastAPI endpoints
- `links.db` — Location for the SQLite DB (auto-created at runtime)
- `tests/test_main.py` — Acceptance tests for URL shortener functionality (`pytest`)
- `tests/AGENTS.md` — Scoped rules for writing and updating tests
- `docs/TASKS.md` — Tasks for one feature implementation
- `README.md` — Explanation of project, how to send a request, and how to install
- `requirements.txt` — Python dependencies

## Install, Run, and Test
```bash
pip install -r requirements.txt
pytest
uvicorn main:app --reload    # http://localhost:8000  (docs at /docs)
```

Try a request against the running server:
```bash
curl -X POST localhost:8000/shorten -H 'Content-Type: application/json' \
  -d '{"url":"https://example.com"}'
# -> {"code":"b","short_url":"/b"}  then GET localhost:8000/<code> redirects
```

## Product Boundaries
### What belongs
- FastAPI endpoints for shortening and sending links, and small supporting features
- Functions to initialize and update the DB

### What does not belong
- No frontend / HTML UI
- No auth / accounts
- No external databases or heavy dependencies

## Change Workflow
1. **Understand:** Read `docs/TASKS.md`, `main.py`, and `tests/test_main.py`.
2. **Test:** Add a failing behavioral test covering success and failure cases.
3. **Implement:** Make the smallest change in `main.py` that satisfies the task.
4. **Verify:** Run `pytest` and confirm all tests pass.

## Stop and Ask When
- User task specifications are vague
- Wants to add a feature that does not belong
