# Week 9 Submission: The Software Factory - Generate & Critique

**Student:** Zuhal Çolak  
**GitHub Account:** [zuhalcolak](https://github.com/zuhalcolak)  
**Standalone Repository:** https://github.com/zuhalcolak/week9-event-rsvp  
**App Source:** https://github.com/zuhalcolak/week9-event-rsvp/tree/main/event-rsvp  
**Writeup:** https://github.com/zuhalcolak/week9-event-rsvp/blob/main/writeup.md  

---

## Deliverables Summary

- **Generated App (`event-rsvp/`):** Full-stack Event RSVP web application (`FastAPI` + `SQLite` + vanilla `HTML/CSS/JS`) with event CRUD, live `yes` vs. capacity tracking, transactional `"Event full"` enforcement (`409 Conflict`), and clear local setup/env docs (`event-rsvp/README.md`, `event-rsvp/.env.example`).
- **Iterations & Commit History:**
  - Commit 1 (`dbd8b69`): Unmodified baseline output from Iteration 1 generation.
  - Commit 2 (`aaf3dc9`): Iteration 2 re-prompt fixing frontend UX bugs (`409` alert wiped on refresh, full-event `"Yes"` radio locking out existing `"yes"` updates, and unconfirmed one-click RSVP deletion).
  - Commit 3 (`4df989d`): Manual engineering fixes hardening strict validation (rejecting boolean `capacity`, compact/date-only `date_time`, and malformed emails), masking public attendee emails (`m***n@example.com`), adding env var configuration (`EVENT_RSVP_DB_PATH`, `EVENT_RSVP_SEED_DEMO`), enabling SQLite WAL mode + `busy_timeout`, removing import-time DB side effects, and adding a 13-test `pytest` suite.
  - Commit 4 (`3051a9e`): Complete `README.md` (prereqs, install, run, env) and `writeup.md`.
- **Verification:**
  - **13/13 tests passing** (`pytest -v`), including a 10-thread concurrent RSVP capacity race test.
  - **Code quality:** `black --check .`, `ruff check .`, and `node --check static/app.js` all pass with zero warnings.
  - Before/after probe evidence preserved in `evidence/`.
