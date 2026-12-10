# Part I — concurrent agents: hand-back reports

Both agents were started in the same turn (run in parallel), each in its own git worktree.

| Agent | Worktree | Branch | Task | Commit |
|---|---|---|---|---|
| A | `../recipe-task-a` | `task-a` | 2. Tag filter | `0228995` |
| B | `../recipe-task-b` | `task-b` | 1. Shopping list | `c8c2c1b` |

## Agent A report (summary)

- `list_recipes` takes `tag: str | None`; tag stripped + lower-cased; blank tag = no filter;
  filtering in Python keeps `ORDER BY id`.
- 4 tests with a `uuid` suffix so they only assert on their own records.
- `ruff` first flagged 2 × RUF059 (unused unpacked variable) → fixed with `a, _ = ...`.
- Merge risks it predicted: black reformatted starter lines both agents might touch;
  both agents append tests to the end of `test_main.py`.

## Agent B report (summary)

- `GET /shopping-list?ids=1,2,3` → `{"recipe_ids": [...], "items": [...]}`; one
  `SELECT ... WHERE id IN (...)`; de-dup ignoring case/whitespace, first spelling wins,
  first-seen order.
- 422 for malformed ids (`1,abc`, `1,,2`, trailing comma) or `ids=`; 404 naming unknown ids.
- 5 tests, each creating its own recipes.
- Merge risks it predicted: identical black reformatting of starter lines; both branches
  append to the end of both files.

## What actually happened when landing

- `task-a` merged cleanly into `main`.
- `task-b`: `main.py` merged cleanly (both agents' black edits were byte-identical);
  `test_main.py` conflicted because both appended tests at the end → resolved by keeping
  both blocks. Exactly the collision both agents predicted.
