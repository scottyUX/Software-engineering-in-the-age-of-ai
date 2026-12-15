# Starter — Link Shortener

A tiny FastAPI + SQLite service that you will make easier for a coding agent to understand and modify. The application already works; you will add repository guidance, one scoped instruction, one reusable workflow, and complete one feature.

## Setup

```bash
pip install -r requirements.txt
pytest                       # 5 tests should pass
uvicorn main:app --reload    # http://localhost:8000  (docs at /docs)
```

## Try it

```bash
curl -X POST localhost:8000/shorten -H 'Content-Type: application/json' \
  -d '{"url":"https://example.com"}'
# -> {"code":"b","short_url":"/b"}
# GET localhost:8000/b redirects, GET localhost:8000/stats/b returns {"url": ..., "clicks": N}
```

## Files

- `main.py` — the app (`POST /shorten`, `GET /{code}`, `GET /stats/{code}`)
- `tests/test_main.py` — the pytest suite (with `tests/conftest.py` for import path setup)
- `docs/TASKS.md` — candidate feature tasks
- `AGENTS.md` — root repository guidance for coding agents
- `tests/AGENTS.md` — scoped testing rules
- `.agents/skills/implement-feature/SKILL.md` — reusable feature-implementation skill
