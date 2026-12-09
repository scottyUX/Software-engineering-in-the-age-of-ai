# Week 6 Submission (AI Code Review & Testing): Riza Arslan

**Repository:** https://github.com/xXx0001-crybto/week6-habit-tracker

Completed on the Habit Tracker starter. Tasks implemented: **1 — Streak** and **2 — Validation**. AI PR reviewer: **CodeRabbit**.

| Deliverable | Link |
|---|---|
| PR — Streak (`GET /habits/{id}/streak`) | [#1](https://github.com/xXx0001-crybto/week6-habit-tracker/pull/1) |
| PR — Validation (blank names, malformed `day`) | [#2](https://github.com/xXx0001-crybto/week6-habit-tracker/pull/2) |
| Guardrails (black, ruff, pytest in GitHub Actions) | [`ci.yml`](https://github.com/xXx0001-crybto/week6-habit-tracker/blob/main/.github/workflows/ci.yml), [`pyproject.toml`](https://github.com/xXx0001-crybto/week6-habit-tracker/blob/main/pyproject.toml) |
| Failing test fails the build (real CI run) | [run 48205285556](https://github.com/xXx0001-crybto/week6-habit-tracker/actions/runs/48205285556) |
| Writeup | [`writeup.md`](https://github.com/xXx0001-crybto/week6-habit-tracker/blob/main/writeup.md) |

- Each feature starts with the agent's one-shot implementation, followed by a separate commit with fixes from a line-by-line review. The manual review was AI-assisted; I checked each finding and made the decisions, and the writeup says so.
- My review found the big behaviour bugs (an unknown habit returned 200, one bad stored day crashed the streak with a 500, blank names and Unix timestamps were accepted). CodeRabbit found nothing on PR #1, but on PR #2 it caught a bug in my own fix (the length limit ran before trimming) and an undeclared Pydantic 2 requirement. I reproduced both and fixed them in a third commit.
- `pytest`: **11 passed** on the streak branch and **21 passed** on the validation branch. ruff and black are clean, and CI is green on both PRs.
