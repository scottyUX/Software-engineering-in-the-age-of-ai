# Starter — Recipe Box

A tiny FastAPI + SQLite service with a static frontend. Your playground for concurrent
agents and a generator–critic loop.

## Setup
```bash
pip install -r requirements.txt
pytest                      # 61 tests should pass
uvicorn main:app --reload   # http://localhost:8000  (UI at /, docs at /docs)
```

## Endpoints
- `POST /recipes` `{ "title": ..., "ingredients": [...], "tags": [...] }`
- `GET /recipes`, `GET /recipes/{id}`
- `GET /recipes/{id}/scaled?factor=2` — recipe with leading ingredient quantities scaled

## Ingredient scaling: design notes and limitations
- **Factor range:** `factor` is required and must be finite, `> 0` and `<= 1000`;
  otherwise 422. There is no lower bound beyond `> 0`: tiny factors give tiny
  quantities, rounded to 3 decimals or, below that, 3 significant digits in plain
  notation (`0.000001`, never `1e-06`).
- **What is scaled:** only a leading integer, decimal (`1.5`, `.5`), fraction (`1/2`)
  or mixed number (`1 1/2`). The rest of the text is kept as is. Ingredients without
  such a quantity (`salt to taste`) are returned unchanged.
- **Ambiguous quantities are left unchanged** rather than guessed: comma decimals
  (`1,5`), compact ranges (`1-2`), malformed mixed numbers (`2 1/2-3`), a mixed number
  directly followed by a comma (`2 1/2, sifted`), and values too large to represent.
- **Unicode fractions are not parsed:** `½ cup` is unchanged, but in `1 ½ cups` only
  the `1` is scaled (`2 ½ cups` for factor 2), which is wrong.
- **Spaced ranges are not recognised:** `1 - 2 cloves` and `1 to 2 eggs` scale only
  the first number (`2 - 2 cloves`), which is wrong; only `1-2` is detected.
- Results are decimal (`1/2` × 3 → `1.5`); units and plurals are not converted.

## Parallel work with git worktrees
```bash
git worktree add ../recipe-task-a -b task-a
git worktree add ../recipe-task-b -b task-b
```

## Files
- `main.py` — the app
- `static/index.html` — minimal UI
- `test_main.py` — pytest suite
- `docs/TASKS.md` — independent tasks (safe to run in parallel)
