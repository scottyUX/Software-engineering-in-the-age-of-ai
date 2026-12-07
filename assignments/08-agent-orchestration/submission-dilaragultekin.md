# Week 8 — Agent Orchestration: Dilara Gültekin

- **Repository:** https://github.com/dilaragultekin/week8-recipe-box
- **Write-up:** https://github.com/dilaragultekin/week8-recipe-box/blob/main/writeup.md
- **Generator–critic transcript:** https://github.com/dilaragultekin/week8-recipe-box/blob/main/docs/generator-critic/transcript.md
- **Tooling:** a Claude session as orchestrator, launching separate Claude sub-agents in parallel, each in its own git worktree.

## Part I — Concurrent agents
| Agent | Task | Worktree / branch | Ran | Tests |
|---|---|---|---|---|
| A | 1 — `GET /shopping-list?ids=...` | `../recipe-task-a` / `task-a` | 01:16:18–01:16:41 | 9 |
| B | 2 — `GET /recipes?tag=...` | `../recipe-task-b` / `task-b` | 01:16:19–01:16:33 | 8 |

Collision control: workspace boundaries per agent, region ownership in `main.py` (A appends only,
B edits only `list_recipes`), new files for tests and logs, temporary DB per test, only the
orchestrator merges. Both branches merged cleanly; a scratch experiment shows that both appending
at the end of `main.py` would conflict, and the third (unruled) branch really did conflict.

## Part II — Generator–critic loop (Task 3, ingredient scaling)
Round 0 (26 tests) → **REVISE** (thousands separator read as decimal, tiny factors → 0) →
revision 1 (42 tests) → APPROVE, then **REVISE** after a strict rubric re-check (`factor=1e30` → HTTP 500,
33% rounding error) → revision 2 (64 tests) → **APPROVE**. Two revision rounds, each a separate commit.

**On `main`: tasks 1–3 done, 81 tests pass.**
