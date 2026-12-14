# Week 8 Submission — RXD3

> **Draft — not a completed hand-in yet.** The student's supplied personal reflection is staged locally and awaits explicit confirmation before the final writeup is published. This PR will remain in draft until those steps are finished.

- GitHub username: **RXD3** ([Rxd3](https://github.com/Rxd3))
- Assignment: **Agent Orchestration**
- Project: https://github.com/Rxd3/week-08-recipe-box
- Writeup: https://github.com/Rxd3/week-08-recipe-box/blob/main/writeup.md

## Completed work

Extended the official Recipe Box starter with Shopping List and Tag Filter.
Two independent native Codex agents worked concurrently in separate Git
worktrees and branches, with 82 seconds of recorded overlap. Both features were
integrated and checked together. The generator–critic loop includes two actual
revision rounds, all review records and final critic signoff. The second round
is accurately identified as a voluntary improvement after initial approval.

## Final verification

- Pytest: **34 passed**; Black and Ruff passed.
- Original starter: **3 tests passed** before implementation.
- Actual command timestamps, agent outputs, worktree inventory and API example
  responses are preserved, with autonomy and collision risks explained.
- [Actual finalization test output](https://github.com/Rxd3/week-08-recipe-box/blob/main/evidence/finalization-tests.json)
- [Concurrency and generator–critic evidence](https://github.com/Rxd3/week-08-recipe-box/tree/main/evidence)
- [GitHub CI](https://github.com/Rxd3/week-08-recipe-box/actions)
