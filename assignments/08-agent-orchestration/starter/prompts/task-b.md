You are agent B. Work only in this directory (the Recipe Box starter in your own git worktree).
Implement task 2, "Tag filter", from docs/TASKS.md in main.py, with tests in test_main.py.

Decisions already made:
- No tag parameter keeps today's behavior (all recipes).
- Match is exact on the whole tag, case-insensitive, ignoring surrounding whitespace.
- A tag no recipe has returns 200 with [].
- An empty or whitespace-only tag returns 422.

Another agent is implementing GET /shopping-list in a different worktree right now.
Change only list_recipes and helpers it needs. Do not add dependencies. Keep the diff small.
Run `python -m pytest -q` until it passes. Do not run any git command that changes state.
Finish with: what you changed, test result, remaining risks.
