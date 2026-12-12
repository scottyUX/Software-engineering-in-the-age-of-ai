# Week 7 — Agent Orchestration: Writeup

## Part I — Concurrent Agents (Git Worktrees)

### Tasks Selected
From `starter/docs/TASKS.md`, we ran two independent backend tasks concurrently:
- **Agent A (`Shopping List Agent`) — Task 1: Shopping list** (`GET /shopping-list?ids=1,2,3`), implemented on branch `task-a` in worktree `../recipe-task-a` (commit `7c6f67a`).
- **Agent B (`Tag Filter Agent`) — Task 2: Tag filter** (`GET /recipes?tag=breakfast`), implemented on branch `task-b` in worktree `../recipe-task-b` (commit `2540d2e`).

### Worktree Setup & Isolation
Both worktrees were created from `week-7-agent-orchestration`:
```bash
git worktree add ../recipe-task-a -b task-a
git worktree add ../recipe-task-b -b task-b
```
Each agent was explicitly scoped to its own worktree directory and branch, preventing simultaneous writes to the same working tree or index. Because `recipes.db`, `.pytest_cache/`, and `__pycache__/` are gitignored, running `pytest` concurrently in both worktrees produced no binary database or cache conflicts in git.

### Collisions & Risks Observed
1. **Merge conflict in `starter/test_main.py`:** `starter/main.py` auto-merged cleanly because `task-a` added new helpers/routes at the bottom while `task-b` modified `list_recipes`. However, both agents appended new unit tests to the end of `starter/test_main.py`, causing a content conflict at the tail of the file during `git merge task-b` (resolved in merge commit `24724ab` by keeping both test suites; all 13 tests passed).
2. **Pre-commit environment mismatch:** `.githooks/pre-commit` invokes `python3 -m ruff`, which initially failed in `task-b` because the system `python3` lacked `ruff` while `.venv/bin/ruff` was present. Prepending `.venv/bin` to `PATH` allowed the pre-commit gate (`ruff format --check`, `ruff check`, `pytest -q`) to pass cleanly.
3. **Shared-file risk:** Even when endpoints are logically independent, adding tests to a single `test_main.py` file creates a predictable append-conflict hotspot; splitting tests by feature (e.g., `test_shopping_list.py`, `test_tags.py`) would eliminate that conflict entirely.

---

## Part II — Generator–Critic Loop (Task 3: Ingredient Scaling)

**Task:** `GET /recipes/{id}/scaled?factor=2` (returns the recipe with leading ingredient quantities scaled without mutating the database).

**Rubric:**
1. **Correctness:** Spec compliance, 404 on unknown recipe, 400/422 on invalid `factor`, handling integers/decimals/fractions/mixed numbers/non-numeric ingredients, precision, and DB non-mutation.
2. **Tests:** Happy paths, precision, error status codes, and edge cases.
3. **Clarity:** Clean decomposition, minimal duplication, and `ruff` compliance.

### Transcript

**Round 1 — Generator (Initial Implementation):**
- Implemented `GET /recipes/{recipe_id}/scaled` with `factor: float`, validating `math.isfinite(factor)` and `factor > 0` (400 otherwise), reusing `get_recipe(recipe_id)` for 404 handling, and using `Decimal` arithmetic with `_LEADING_QTY_RE`, `_scale_ingredient`, and `_format_quantity`.
- Added 4 unit tests (`test_scale_recipe_quantities`, `test_scale_recipe_float_precision`, `test_scale_recipe_unknown_404`, `test_scale_recipe_invalid_factor`). `pytest`: 17 passed.

**Round 1 — Critic Review (`VERDICT: REVISE`):**
- **Correctness:** `_format_quantity` formats values with `f"{value:.6f}"`, which rounds tiny positive values (e.g., `factor=1e-8` on `"1 g salt"`) down to `"0.000000"` and outputs `"0 g salt"`.
- **Tests:** Missing unit tests for zero-denominator fractions (`"1/0 tsp"`, `"1 1/0 tsp"`), ranges (`"1-2 cups sugar"`), leading whitespace (`"  2 eggs"`), and tiny positive factors (`1e-8`).
- **Clarity / Checks:** Requested `ruff check` and `ruff format --check` verification.

**Revision Round 1 — Generator:**
- Updated `_format_quantity` so values with `0 < value < Decimal("0.000001")` use `f"{value.normalize():f}"` instead of rounding to `"0"` or emitting scientific notation.
- Added `test_scale_recipe_edge_cases` covering `1/0`, `1 1/0`, `1-2 cups sugar`, `"  2 eggs"`, and `factor=1e-8`.
- Ran `pytest -v` (18 passed), `ruff check`, and `ruff format --check` (all passed).

**Round 2 — Critic Review (`VERDICT: REVISE`):**
- **Clarity:** Flagged duplicated `den = int(...); if den == 0: return ingredient` logic across the `if whole is not None:` and `elif frac_num is not None:` branches in `_scale_ingredient`.
- **Tests:** Noted that repeating-decimal fraction scaling (`"1/3 cup milk"` with `factor=3` -> `"1 cup milk"`) was not explicitly tested.

**Revision Round 2 — Generator:**
- Unified mixed and simple fraction parsing in `_scale_ingredient` under a single `if whole is not None or frac_num is not None:` branch with one shared `den == 0` guard and `Decimal(whole or 0) + Decimal(num) / Decimal(den)`.
- Added `"1/3 cup milk"` scaled by `factor=3` asserting `"1 cup milk"` in `test_scale_recipe_edge_cases`.
- Re-ran `pytest -v` (18 passed), `ruff check`, and `ruff format --check` (all passed).

**Round 3 — Critic Review (`VERDICT: APPROVED`):**
- Verified all three rubric criteria (Correctness, Tests, Clarity) are satisfied with no remaining duplication or untested edge cases.

---

## Autonomy Levels & Supervision
- **Part I agents (`Shopping List Agent`, `Tag Filter Agent`):** Granted write access and local test/commit autonomy strictly within their own git worktrees (`../recipe-task-a`, `../recipe-task-b`). I supervised at the merge boundary—reviewing the `test_main.py` conflict, resolving it without dropping either agent's tests, running the combined suite, and removing the temporary worktrees.
- **Part II agents (`recipe-generator`, `recipe-critic`):** Separated privileges intentionally. The Generator had write/test tools (`EnableWriteTools=true`) but was instructed not to commit; the Critic had read-only tools (`EnableWriteTools=false`) so it could only inspect files and issue `REVISE` or `APPROVED` verdicts. I acted as the orchestrator routing messages between them, enforcing the rubric, and verifying final `pytest` and `ruff` results before committing.

## What I Learned
Orchestrating multiple agents works best when filesystem boundaries and role permissions are explicit from the start. Git worktrees completely eliminated working-tree collisions during parallel development, though shared append-heavy files like `test_main.py` still create predictable merge conflicts at integration time. In the generator–critic loop, separating a write-capable generator from a read-only critic kept reviews objective and surfaced subtle edge cases (like tiny positive `Decimal` formatting and duplicated fraction guards) that a single pass missed. Finally, automated gates like `pytest` and `ruff` are essential for making multi-agent handoffs fast and trustworthy.
