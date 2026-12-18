# Week 4 Submission — Tassnim-hup

**Name:** Tassnim ghellab
**ID:** 2309115423
**GitHub:** Tassnim-hup

**Project repository:** https://github.com/Tassnim-hup/ai-week04-agentic-codebase-structure

## Summary
- **AGENTS.md** (repo root, 47 lines): describes the link shortener, key files, install/run/test commands, API contract, product boundaries, and the understand → test → implement → verify workflow.
- **Scoped instruction:** `.claude/rules/tests.md`, limited to `test_*.py`, so it loads only when test files are involved.
- **Reusable workflow:** `.claude/skills/implement-feature/SKILL.md`, covering read → inspect → plan → failing test → smallest change → pytest → summary.
- **Feature:** click counter. `GET /<code>` increments `clicks` on each successful redirect. `GET /stats/{code}` returns the URL and click count. Failed visits do not change any counter.
- **Migration:** an existing database without the `clicks` column is upgraded automatically on startup, and existing rows are kept.
- **Tests:** 9 pytest tests pass, covering success and failure cases, isolation between links, and the migration. `conftest.py` points tests at a temporary database.
- **Writeup:** `writeup.md` in the project repo.

## Verification
- `pytest` in the project repo: 9 passed.
