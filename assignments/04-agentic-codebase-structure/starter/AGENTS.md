# Link Shortener

A minimal FastAPI + SQLite URL shortener service.

## Architecture & Key Files
- `main.py` — FastAPI app, SQLite initialization (`init_db`), base62 encoder (`encode`), and endpoints:
  - `POST /shorten` — validates `http://`/`https://` URLs, stores in `links.db`, returns `{"code", "short_url"}`.
  - `GET /{code}` — redirects (`307`) to the stored URL or returns `404`.
- `tests/test_main.py` — `pytest` behavioral test suite using FastAPI's `TestClient`.
- `docs/TASKS.md` — feature backlog.
- `links.db` — local SQLite database (auto-created on startup).

## Setup, Run, and Test
```bash
# Activate local venv if present: source .venv/bin/activate
pip install -r requirements.txt
pytest                       # Run all tests
uvicorn main:app --reload    # Run dev server at http://localhost:8000 (/docs for OpenAPI)
```

## Product Boundaries
- **In scope:** Core URL shortening, redirection, and small single-service enhancements (aliases, stats, expiry) in FastAPI + SQLite.
- **Out of scope:** User accounts/authentication, frontend UI, external databases, microservices, or multi-file refactors. Keep the codebase small and self-contained.

## Change Workflow
1. **Understand:** Read the task in `docs/TASKS.md`, `main.py`, and existing tests before editing.
2. **Test:** Write a failing behavioral test covering success and failure/edge cases first.
3. **Implement:** Make the smallest clean change in `main.py` to satisfy the task.
4. **Verify:** Run `pytest` and confirm all original and new tests pass.
