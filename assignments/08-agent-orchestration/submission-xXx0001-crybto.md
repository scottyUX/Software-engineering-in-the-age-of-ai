# Week 8 Submission (Agent Orchestration): Riza Arslan

**Repository:** https://github.com/xXx0001-crybto/week8-recipe-box

Completed on the Recipe Box starter with Claude sub-agents, each in its own git worktree.

| Deliverable | Link |
|---|---|
| Writeup (concurrency notes, autonomy levels, what I learned) | [`writeup.md`](https://github.com/xXx0001-crybto/week8-recipe-box/blob/main/writeup.md) |
| Generator–critic transcript | [`docs/generator-critic-transcript.md`](https://github.com/xXx0001-crybto/week8-recipe-box/blob/main/docs/generator-critic-transcript.md) |
| Parallel agents' logs | [`docs/agent-logs/`](https://github.com/xXx0001-crybto/week8-recipe-box/tree/main/docs/agent-logs) |
| Branches | [`task-a`](https://github.com/xXx0001-crybto/week8-recipe-box/tree/task-a), [`task-b`](https://github.com/xXx0001-crybto/week8-recipe-box/tree/task-b), [`task-c`](https://github.com/xXx0001-crybto/week8-recipe-box/tree/task-c) |

- **Part I:** two agents ran at the same time in separate worktrees (both started 01:57:58 UTC): agent A built the tag filter, agent B the shopping list. Written collision rules (which part of `main.py` each could edit, tests in separate files) let both branches merge with no conflicts.
- **Part II:** a generator–critic loop on ingredient scaling, with a fresh critic each round, a 3-part rubric and a sign-off rule. The critic rejected rounds 0–2 (decimals instead of fractions, "2 to 3 cups" ×2 → "4 to 3 cups", and a crash on "0 cups" that a fix had introduced) and signed off after **3 revision rounds**.
- Merging the third branch conflicted with the shopping list (both appended to `main.py`); I resolved it and the writeup discusses it. **52 tests pass** on `main`.
