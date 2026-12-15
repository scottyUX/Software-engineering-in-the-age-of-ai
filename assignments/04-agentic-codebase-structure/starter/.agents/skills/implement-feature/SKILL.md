---
name: implement-feature
description: >-
  Use this skill when implementing a new feature or task from docs/TASKS.md
  in the link-shortener repository. Guides the agent through reading guidance,
  writing a failing behavioral test first, making the minimal implementation,
  verifying with pytest, and summarizing risks.
---

# Implement Feature

Follow these steps in order when implementing a feature in this repository:

1. **Read the task and repository guidance**
   - Read the selected task in `docs/TASKS.md` (or the user's task specification).
   - Read root `AGENTS.md` and scoped `tests/AGENTS.md` so product boundaries and testing rules are clear.

2. **Inspect the related code and tests**
   - Read `main.py` and `tests/test_main.py` (plus `tests/conftest.py` if needed) to understand existing routes, database schema, and test patterns.

3. **State expected behavior and affected files**
   - Before editing, clearly state:
     - Expected endpoint behavior, status codes, and failure/edge cases.
     - Which files will be modified (typically `main.py` and `tests/test_main.py`).

4. **Add a failing behavioral test**
   - Follow `tests/AGENTS.md`: test through FastAPI `TestClient`, cover both success and failure/edge cases, and keep tests order-independent.
   - Run `pytest` to confirm the new test fails for the expected reason before changing `main.py`.

5. **Implement the smallest change**
   - Update `main.py` with the minimal code and SQLite changes needed to satisfy the task while respecting the product boundaries in `AGENTS.md`.
   - If the SQLite schema changes, handle existing `links.db` files cleanly or note the impact.

6. **Run `pytest`**
   - Run `pytest` from `starter/` and confirm all existing and new tests pass.

7. **Summarize the change and remaining risks**
   - Report what changed, which tests ran and passed, and any remaining risks, assumptions, or edge cases.
