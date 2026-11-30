# Week 6 — AI Code Review & Testing: Habit Tracker


- **Implementation agent:** Antigravity
- **AI reviewer:** CodeRabbit 
- **Tasks chosen:** (1) Streak, (2) Validation


---

## 1. Guardrails (Part I)

Added in commit "Add black+ruff guardrails and check.sh" directly on `main`.

| Command | What it does | What it catches |
|---|---|---|
| `black --check .` | Verifies formatting without rewriting files | Inconsistent style, line-length drift, noisy diffs |
| `ruff check .` | Lints (rules `E, F, I, B, UP` in `pyproject.toml`) | Unused imports/variables (F), import order (I), likely bugs such as bare `raise` inside `except` (B), outdated syntax (UP), long lines (E) |
| `pytest` | Runs the test suite | Behavioural regressions |
| `./check.sh` | Runs all three with `set -e` | Any single failure returns a non-zero exit code |

Setup and run:

```bash
cd starter
pip install -r requirements.txt   # now includes black and ruff
black .            # auto-format
ruff check --fix . # auto-fix lint
./check.sh         # the gate: must exit 0
```

**Proof that a failing test fails the build:** I appended `def test_fail(): assert 1 == 2`
to `test_main.py` and ran `./check.sh`. `pytest` reported 1 failure and the script exited
with code **1**. I then reverted the change. (Any CI step that runs `./check.sh` would
therefore go red.)

Configuration lives in `pyproject.toml` (line length 88 for both tools).

---

## 2. PR 1 — Streak

### My manual review (line by line, before opening the PR)


1. **Spec ambiguity — no check-in today.** "Up to and including today" means a user who
   checked in every day until yesterday shows streak `0`. I implemented it literally and
   covered it with `test_streak_zero_if_no_checkin_today`; flagged as a product tradeoff.
2. **Duplicate check-ins.** The `checkins` table has no uniqueness constraint, so the same
   day can be stored twice. Counting rows would inflate the streak, so I use `SELECT DISTINCT` plus
   a `set` of dates (test: `test_streak_ignores_duplicate_checkins`).
3. **Future-dated check-ins.** A check-in for tomorrow must not extend the streak (test added).
4. **Unvalidated `day` strings already in the DB.** `date.fromisoformat` raises on bad data,
   which would turn one bad row into a 500. I skip unparseable rows.
5. **Testability of "today".** Using `date.today()` inline makes tests depend on the clock,
   so I wrapped it in `_today()` and added a test that monkeypatches it.
6. **Unknown habit** returns 404, consistent with the checkin endpoint.
7. **Known limitation, not fixed:** `date.today()` is the *server's* local date, not the
   user's timezone; around midnight a user may see a streak reset early or late.
8. **Known limitation, not fixed:** all of a habit's distinct days are loaded into memory.
   Fine for this scale; a recursive SQL query would scale better.

### AI review (CodeRabbit) on PR 1


| # | CodeRabbit comment (paraphrase or quote) | Valid? | Action taken |
|---|---|---|---|
| 1 | <fill in> | <yes / no / partly> | <fixed / ignored + why> |
| 2 | <fill in> | | |
| 3 | <fill in> | | |

### Human vs. AI — PR 1

- **Where the AI was better:** <fill in after seeing the review, with a concrete example>
- **Where the AI was worse / noisy:** <fill in with a concrete example>
- **Things only I caught (e.g. #1 product ambiguity, #7 timezone):** <confirm after comparing>
- **Things only the AI caught:** <fill in>

---

## 3. PR 2 — Validation

### My manual review


1. **Where validation lives.** I used Pydantic `field_validator`s on `HabitIn` / `CheckinIn`,
   so rules are enforced by the model and both endpoints share them.
2. **Status code: 422 vs 400.** The task allows either. 422 is what FastAPI already returns
   for body errors, so the new errors have the same response shape as existing ones.
3. **Error message clarity.** Messages say what is wrong *and* the expected format
   (`day must be a valid ISO date (YYYY-MM-DD)`). Tests assert on the message text, not just the status.
4. **`date.fromisoformat` is more permissive than "YYYY-MM-DD"** on Python 3.11+
   (it accepts forms like `20260922`). I normalise with `.isoformat()` so stored values always have one shape,
   which keeps `ORDER BY day` and the streak logic correct.
5. **Whitespace.** Names are stripped; `"   "` is rejected; `"  Meditate  "` is saved as `"Meditate"`.
6. **Invented rule.** I added a 100-character maximum name length. It is not in the task, so it is
   called out in the PR as a deliberate choice that is easy to remove.
7. **Ordering of errors.** Body validation runs before the handler, so an unknown habit with a bad
   `day` gives 422, not 404. I documented this with a test instead of changing it.
8. **Failure leaves no side effects.** Rejected check-ins are verified not to be stored.
9. **Not done:** existing rows saved before validation existed are not migrated or cleaned.

### AI review (CodeRabbit) on PR 2


| # | CodeRabbit comment | Valid? | Action taken |
|---|---|---|---|
| 1 | <fill in> | <yes / no / partly> | <fixed / ignored + why> |
| 2 | <fill in> | | |
| 3 | <fill in> | | |

### Human vs. AI — PR 2

- **Where the AI was better:** <fill in>
- **Where the AI was worse / noisy:** <fill in>
- **Things only I caught:** <fill in>
- **Things only the AI caught:** <fill in>

---

## 4. What I learned

Guardrails and LLM review catch different things: black, ruff and pytest are fast, deterministic and
free of opinion, so they settle style and regressions and leave nothing to argue about, while the AI reviewer
looks at intent and edge cases that no linter encodes. The review that mattered most was still mine, because
decisions like "what counts as a streak" depend on product intent the reviewer cannot see.
I trust AI review as a second pair of eyes whose comments I must verify
one by one, not as an approval, and I would not merge on its summary alone.
