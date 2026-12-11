# Week 8 submission: Berke Eren Akçay

Repository: https://github.com/berkekcay/recipe-box-orchestration

Tool: Claude Code (Claude Opus 5.5). One main session orchestrated separate subagents,
each with its own context and a written brief.

- **Part I, concurrent agents:** Task 1 (shopping list) and Task 2 (tag filter) ran at the
  same time in two git worktrees (`task-a`, `task-b`); their timestamps overlap. Both
  landed on `main`. The one collision, both agents appending tests to the end of
  `test_main.py`, is documented with how I resolved it.
- **Part II, generator-critic loop:** Task 3 (ingredient scaling). A critic agent reviewed
  against a written rubric and could not edit code: v1 got REVISE with 8 issues, v2 got
  REVISE with 1 new bug that v2's own fix introduced, v3 got APPROVE. Two revision rounds,
  full transcript in
  [docs/agent-logs/generator-critic.md](https://github.com/berkekcay/recipe-box-orchestration/blob/main/docs/agent-logs/generator-critic.md).
- 20 tests pass. Autonomy levels, supervision and what I learned are in
  [writeup.md](https://github.com/berkekcay/recipe-box-orchestration/blob/main/writeup.md).
