# Week 4 Submission: Barış Yıldız

**Project repository:** https://github.com/babrisa/job191-week4
**Writeup:** https://github.com/babrisa/job191-week4/blob/main/writeup.md

## Summary
- `AGENTS.md` (48 lines) with a `CLAUDE.md` import, scoped `tests/AGENTS.md`, and a `.claude/skills/implement-feature/SKILL.md` test-first workflow.
- Feature: task 1, **custom alias** (400 invalid / 409 taken or reserved), plus a collision-safe auto-code path the planning stage identified.
- Plan → implement (via the skill) → review stages, each run as a separate Claude Code agent. Review round 1 returned **REVISE** (vacuous regression test, verified by mutation); round 2 returned **ACCEPT**. Transcripts in `agent-runs/`.
- `pytest -q`: 25 passed.
