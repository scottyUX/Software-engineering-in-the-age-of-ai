# Week 6 — AI Code Review & Testing Writeup

**Tools used:** Antigravity (implementation agent) and **CodeRabbit** (AI PR reviewer).

---

## 1. Pull Requests & Commits

- **PR #1 — Streak (`week6-streak` → `week6`):** https://github.com/rinnie010/AI-Augmented-Software-Engineering/pull/5
  - Commit: [`f9f1451`](https://github.com/rinnie010/AI-Augmented-Software-Engineering/commit/f9f1451) (`Add GET /habits/{id}/streak endpoint and tests`)
- **PR #2 — Validation (`week6-validation` → `week6`):** https://github.com/rinnie010/AI-Augmented-Software-Engineering/pull/3
  - Commit: [`11b1325`](https://github.com/rinnie010/AI-Augmented-Software-Engineering/commit/11b1325) (`Validate habit names and ISO check-in dates with tests`)

---

## 2. Part I — Guardrail Setup

All deterministic guardrails live in `starter/` ([`pyproject.toml`](pyproject.toml), [`requirements.txt`](requirements.txt)) and run automatically on pushes and PRs via [`.github/workflows/week6-ci.yml`](../../../.github/workflows/week6-ci.yml):

| Guardrail | Command | What it catches |
| :--- | :--- | :--- |
| **Black** | `black --check .` | Formatting drift (line length > 88, inconsistent quotes, indentation, spacing, trailing commas) so PR diffs stay clean and reviews focus on logic. |
| **Ruff** | `ruff check .` | Static lint issues configured via `select = ["E", "F", "I", "B"]`: style errors (`E`), undefined names and unused imports/variables (`F`), unsorted imports (`I`), and common Python bug patterns (`B`). |
| **Pytest** | `pytest` | Behavioral regressions on API routes and edge cases. Verified with a failing test (`assert 1 == 2`) that `pytest` exits with code `1`, failing the CI build. |

---

## 3. Manual Review vs. AI Review (CodeRabbit)

### PR #1 — `GET /habits/{id}/streak` (`week6-streak`)

- **My manual review:**
  - Verified the streak semantics ("up to and including today"): if today has no check-in, the current streak is `0`; if today is checked in, consecutive prior days are counted backwards via `_compute_streak(checkin_days, date.today())`.
  - Checked API consistency and edge cases: returned `404` (`unknown habit`) when `habit_id` does not exist, used `SELECT DISTINCT day` + a `set[date]` so duplicate same-day check-ins only count once, ignored future check-ins, and gracefully skipped any non-ISO strings in existing DB rows.
- **CodeRabbit's review:**
  1. **Out-of-range `habit_id` → HTTP 500:** Flagged that `habit_id: int` is unbounded, so values above SQLite's signed 64-bit integer limit (`> 9223372036854775807`, e.g., `/habits/9223372036854775808/streak`) raise `OverflowError` in `sqlite3` before the `if habit is None` check runs, returning `500` instead of `404`.
  2. **Midnight test flakiness:** Flagged that `test_streak_consecutive_days` and `test_streak_deduplicates_same_day_and_ignores_future` evaluate `date.today()` separately in test setup and inside `get_streak()`, so crossing midnight mid-test would flip expected values. Suggested patching `main.date` to a fixed date.
- **Where the AI was better vs. worse:**
  - **Better:** CodeRabbit caught two subtle non-obvious edge cases I missed in manual review — SQLite's 64-bit `INTEGER` `OverflowError` boundary and a midnight race condition in the tests.
  - **Worse / caveats:** Its suggested test fix (`"Patch main.date to return a fixed date"`) did not note that `datetime.date` is an immutable C extension type (`monkeypatch.setattr(main.date, "today", ...)` raises `TypeError`) and that `main.py` also calls `date.fromisoformat`, so patching requires either a `date` subclass or a wrapper helper like `_today()`. It also flagged an unbounded `habit_id` pattern that was already present in the starter's existing endpoints.

### PR #2 — Input Validation (`week6-validation`)

- **My manual review:**
  - Checked `HabitIn.validate_name`: strips whitespace so `"   "` / `"\t\n"` are rejected (`422` with `"habit name must not be empty"`) and `"  Drink water  "` normalizes cleanly.
  - Checked `CheckinIn.validate_day`: paired `re.fullmatch(r"\d{4}-\d{2}-\d{2}", value)` with `date.fromisoformat(value)` because Python 3.12's `date.fromisoformat` otherwise accepts compact/week formats like `"20260922"`, while still catching impossible calendar dates like `"2026-02-30"` and `"2026-13-01"` with a consistent `422` message (`"day must be a valid YYYY-MM-DD date"`).
- **CodeRabbit's review:**
  - Returned **"No actionable comments"** (approved the diff without flagging bugs or style issues, as the validators, `422` messages, and 11 new parametrized test cases were clean and covered invalid formats and calendar dates).
- **Where the AI was better vs. worse:**
  - **Better:** Avoided noisy nitpicks on a focused, well-tested diff—confirming that once deterministic guardrails (`black`, `ruff`, `pytest`) and thorough unit tests are in place, CodeRabbit doesn't invent busywork comments.
  - **Worse / caveats:** Left design and consistency nuances to human review—for example, `HabitIn.name` strips surrounding whitespace (`"  Drink water  "` → `"Drink water"`) while `CheckinIn.day` rejects surrounding whitespace, `POST /habits/{id}/checkin` still leaves `habit_id` unbounded and allows future/duplicate dates, and `test_checkin_rejects_malformed_day` creates a new `"Walk"` habit per parametrized case. It also didn't note that `add_checkin` shares the same unbounded `habit_id` SQLite `OverflowError` pattern it flagged on PR #1.

---

## 4. What I Learned

Combining deterministic guardrails (`black`, `ruff`, `pytest`) with an LLM reviewer like CodeRabbit creates a clean division of labor: deterministic tools catch formatting, unused code, and known test cases instantly, freeing both human and AI review to focus on logic and edge cases. Across the two PRs, CodeRabbit proved genuinely useful on PR #1 by catching a 64-bit SQLite `OverflowError` and a midnight test race condition, while staying quiet ("no actionable comments") on PR #2 where edge cases were already well-tested. At the same time, seeing it suggest patching `main.date` without flagging Python's immutable `datetime.date` type—and miss minor API-ergonomics tradeoffs on PR #2—reinforced why AI reviews cannot replace human judgment. My heuristic going forward is to treat AI review comments as strong leads to verify locally against tests and language semantics rather than authoritative fixes.
