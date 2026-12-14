You are agent A. Work only in this directory (the Recipe Box starter in your own git worktree).
Implement task 1, "Shopping list", from docs/TASKS.md in main.py, with tests in test_main.py.

Decisions already made:
- ids is a comma-separated list of integers. Missing, empty or non-integer ids return 422.
- Any unknown recipe id returns 404 that names the missing ids.
- De-duplicate case-insensitively after trimming whitespace; keep first-seen spelling and order.
- Response: {"ingredients": [...]}

Another agent is implementing the tag filter on GET /recipes in a different worktree right now.
Do not touch list_recipes. Do not add dependencies. Keep the diff small.
Run `python -m pytest -q` until it passes. Do not run any git command that changes state.
Finish with: what you changed, test result, remaining risks.
