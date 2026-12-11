# Agent Instructions: Link Shortener

## Project purpose

This is a tiny FastAPI + SQLite link shortener. Agents should keep changes focused,
preserve the existing API, and add tests for every behavioral change.

## Run locations

- Work from `assignments/05-agentic-codebase-structure/starter/`.
- Install dependencies: `python -m pip install -r requirements.txt`
- Start the app: `python -m uvicorn main:app --reload`
- Run tests: `python -m pytest -q`
- Run lint and formatting checks: `python -m ruff check . && python -m ruff format --check .`
- API docs: `http://localhost:8000/docs`

## Files

- `main.py`: FastAPI routes and SQLite access.
- `test_main.py`: API behavior tests.
- `docs/TASKS.md`: candidate feature tasks.
- `docs/PLAYBOOKS.md`: reusable agent workflows.
- `../../.githooks/pre-commit`: committed lint, format, and test gate at the repo root.

## Safe commands

Safe to run automatically:

- Read-only `git status`, `git diff`, and `git log` commands.
- The test, lint, format-check, and app-start commands above.
- SQLite operations against the temporary test database.

## Forbidden or approval-required commands

Do not run destructive Git commands or delete files. In particular, do not use
`git reset --hard`, `git checkout --`, `git clean`, or broad recursive deletion.
Do not modify the database by hand for tests; use the fixture's temporary SQLite
database instead. Ask before changing dependencies or repository hooks.

## Workflow for a new endpoint

1. Read `docs/TASKS.md` and the relevant section of `main.py` and `test_main.py`.
2. Add a failing test that describes the requested behavior.
3. Run `python -m pytest -q` and confirm the test fails for the intended reason.
4. Implement the smallest production-code change needed.
5. Run the lint, format-check, and test gate.
6. Use a planner to identify requirements, an implementer to change code, and a
   reviewer to check correctness and unintended behavior.

## Completion checks

- [ ] The behavior is covered by a focused test.
- [ ] The full test suite passes.
- [ ] Ruff lint and format checks pass.
- [ ] No unrelated files or database state changed.
