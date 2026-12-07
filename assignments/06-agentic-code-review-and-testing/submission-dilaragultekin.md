# Week 6 — AI Code Review & Testing: Dilara Gültekin

- **Repository:** https://github.com/dilaragultekin/week6-habit-tracker
- **Write-up:** https://github.com/dilaragultekin/week6-habit-tracker/blob/main/writeup.md
- **AI reviewer:** CodeRabbit

## Pull requests

| PR | Branch | Commits | CodeRabbit | CI |
|---|---|---|---|---|
| [#1 Streak: `GET /habits/{id}/streak`](https://github.com/dilaragultekin/week6-habit-tracker/pull/1) | `feature/streak` | agent one-shot → manual-review fixes → fix for CodeRabbit finding + tests | 1 Major finding (malformed stored day → permanent 500), fixed; re-review: Minimal risk | [✅ green](https://github.com/dilaragultekin/week6-habit-tracker/actions/runs/47565765123) |
| [#2 Validation: reject empty names and malformed days (422)](https://github.com/dilaragultekin/week6-habit-tracker/pull/2) | `feature/validation` | agent one-shot → manual-review fixes | No actionable comments; notes on unpinned Pydantic v2 and existing bad rows | [✅ green](https://github.com/dilaragultekin/week6-habit-tracker/actions/runs/47565774394) |

## Part I — Guardrails

- `black --check .`, `ruff check .` (E, W, F, I, **B**) and `pytest`. Black and ruff are pinned in `requirements-dev.txt`; pytest comes unpinned from `requirements.txt`.
- Same three steps in [`.github/workflows/ci.yml`](https://github.com/dilaragultekin/week6-habit-tracker/blob/main/.github/workflows/ci.yml) on every push and PR, and locally with `check.ps1`.
- `conftest.py` gives every test its own temporary SQLite file.
- The write-up shows a failing test making `pytest` exit 1, and ruff's `B904` catching a real issue in the agent's first validation commit.

## Highlights from the human-vs-AI comparison

- **I found, CodeRabbit didn't:** on Python 3.11+ `date.fromisoformat` accepts `"20260922"` and `"2026-W39-1"`,
  so the agent's validation stored non-canonical dates; clock-dependent streak tests; missing edge-case tests;
  timezone off-by-one.
- **CodeRabbit found, I didn't:** on the streak branch a malformed stored day made `/streak` return 500 for that
  habit permanently; also unpinned Pydantic v2 and that existing bad rows are not repaired.
- **Takeaway:** guardrails first on every commit; AI review as a second reviewer, not the approver. It only
  sees the PR's final diff, so it missed problems that were already fixed in later commits.
