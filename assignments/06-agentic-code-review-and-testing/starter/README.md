# Starter — Habit Tracker

A tiny FastAPI + SQLite service for habits and daily check-ins. You'll add two features
on branches, open PRs, and run an AI reviewer.

## Setup
```bash
pip install -r requirements.txt
pytest                      # 3 tests should pass
uvicorn main:app --reload   # http://localhost:8000  (docs at /docs)
```

## Guardrails

Run the full local check suite from this directory:

```bash
pip install -r requirements.txt
pytest
ruff check .
black --check .
```

The checks are designed to fail the build:

- `pytest` catches behavior and API regressions; a failing test exits non-zero.
- `ruff check .` catches import, style, and likely correctness issues.
- `black --check .` requires all Python files to use the project format.

The GitHub Actions workflow runs these same commands on pushes and pull requests.

## Endpoints
- `POST /habits` `{ "name": ... }`
- `GET /habits`
- `POST /habits/{id}/checkin` `{ "day": "2026-09-22" }`
- `GET /habits/{id}/checkins`
- `GET /habits/{id}/streak`

Habit names are stripped and must not be empty. Check-in days must use a valid
`YYYY-MM-DD` date.

## Files
- `main.py` — the app
- `test_main.py` — pytest suite
- `docs/TASKS.md` — the two features to implement
