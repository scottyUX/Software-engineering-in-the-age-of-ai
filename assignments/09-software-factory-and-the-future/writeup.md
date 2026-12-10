# Week 9 Writeup - The Software Factory: Generate & Critique

**Student:** Zuhal Çolak  
**Repository:** https://github.com/zuhalcolak/week9-event-rsvp  
**App Directory:** [`event-rsvp/`](event-rsvp/)  
**Date:** December 2026  

---

## 1. Generation Workflow, Prompts, and Iterations

Instead of using a browser-hosted Bolt session that requires external cloud credentials, I ran the software-factory generation workflow locally using an isolated one-shot AI App Generator agent in Antigravity configured directly from `starter/PROMPT.md` with a self-contained **FastAPI + SQLite + HTML/CSS/JS** stack. The unmodified first-pass output was committed as the baseline (`dbd8b69`), evaluated systematically, refined with a second prompt iteration (`aaf3dc9`), and then hardened directly in code (`4df989d`).

- **Total generator iterations:** **2 prompt iterations** (Iteration 1 initial build + Iteration 2 targeted UX re-prompt), followed by **1 manual engineering pass** for security, strict validation, configuration, and automated testing.

### Prompt - Iteration 1 (Initial Generation)
```text
Build a small Event RSVP web app.

Entities:
- Event: title, description, date/time, location, capacity (integer).
- RSVP: attendee name, email, status (yes / no), linked to an event.

Features:
- Create, view, edit, and delete events (CRUD).
- On an event page, a visitor can RSVP yes or no with their name and email.
- Enforce capacity: block new yes RSVPs once the event is full; show "Event full".
- Show a live count of yes RSVPs vs. capacity on each event.
- Basic validation (required fields, valid email) and friendly error messages.

Tech:
- FastAPI + SQLite backend (main.py, requirements.txt) serving a clean, modern
  static UI (static/index.html, static/styles.css, static/app.js).
- Persistent storage using SQLite (events.db).
- A clean, simple UI that surfaces: list of events, event detail + RSVP form,
  and a "create event" form (plus editing and deleting events).

Deliverable:
- A running app with clear instructions to run it locally.
```

### Prompt - Iteration 2 (Re-Prompt for Frontend UX Bugs)
```text
Fix three UX issues found during evaluation of event-rsvp/static/app.js and
event-rsvp/static/index.html:
1. 409 Conflict alert wiped immediately: when POST /api/events/{id}/rsvps returns
   409 Conflict ("Event full"), calling openEventDetail resets the form and clears
   rsvpFormAlert. Refresh event counts/attendees in the background without wiping
   the error alert or user inputs.
2. Existing "yes" attendee locked out of updating on full events: keep the "Yes"
   radio selectable with a clear note ("Event full - existing 'Yes' updates only")
   so existing "yes" guests can update their name safely while the backend still
   rejects new "yes" RSVPs with 409.
3. One-click unconfirmed RSVP deletion: add a confirmation modal before calling
   DELETE on an attendee RSVP.
4. Replace em-dashes in static/index.html with short dashes (-).
```

---

## 2. Issues Found During Evaluation and How Each Was Fixed

Running the unmodified baseline (`dbd8b69`) and probing its API, UI, and code quality uncovered **6 real issues** (documented with raw before/after logs in [`evidence/baseline-audit.txt`](evidence/baseline-audit.txt) and [`evidence/fixed-audit.txt`](evidence/fixed-audit.txt)):

### Issue 1 - `409 Conflict` "Event full" Alert Instantly Wiped & Existing `"yes"` Attendees Locked Out (UX / Logic Bug)
- **What went wrong:** In `static/app.js`, when a visitor hit a `409 Conflict` race condition on the last spot, the catch handler displayed `rsvpFormAlert` and then immediately called `await openEventDetail(...)`, which ran `clearRsvpErrors()` and `rsvpForm.reset()`, erasing the error message and the user's typed fields milliseconds later. Separately, `renderEventDetail()` unconditionally disabled the `"Yes"` radio button on full events and forced `"No"`, contradicting the UI's own hint ("submit with the same email to update your response") and risking an existing `"yes"` guest accidentally losing their spot.
- **How it was fixed:** **Re-prompted the generator (Iteration 2, commit `aaf3dc9`).** Added a non-destructive `refreshEventDetail()` helper for `409` refreshes and kept the `"Yes"` option selectable with explicit helper copy while relying on the backend's transactional `409` check to reject new `"yes"` RSVPs.

### Issue 2 - Unconfirmed One-Click RSVP Deletion (UX / Safety Gap)
- **What went wrong:** Clicking the small `×` icon next to any guest in `static/app.js` immediately issued `DELETE /api/events/{id}/rsvps/{rsvp_id}` with zero confirmation dialog, making accidental removal of attendees trivial.
- **How it was fixed:** **Re-prompted the generator (Iteration 2, commit `aaf3dc9`).** Generalized `#delete-modal` and wired `openDeleteRsvpModal()` so removing an attendee requires explicit confirmation.

### Issue 3 - Public API Exposed Plaintext Attendee Emails (Security / Privacy Gap)
- **What went wrong:** `GET /api/events/{event_id}` returned every attendee's full raw email address (`maya.lin@example.com`, `liam.patel@example.com`, `sofia.reyes@example.com`) to any unauthenticated visitor, creating an easy PII scraping vector.
- **How it was fixed:** **Fixed by hand (commit `4df989d`).** Added `mask_email()` in `main.py` so public event detail responses mask attendee emails (`m***n@example.com`) while keeping normalized emails in SQLite for accurate duplicate/update matching and returning the submitter's own normalized email in the `POST` receipt.

### Issue 4 - Backend Validation Loopholes: Boolean `capacity`, Compact `date_time`, and Malformed Emails (Correctness Bugs)
- **What went wrong:** Probing the baseline API revealed three real validation bypasses:
  - `POST /api/events` with `"capacity": true` succeeded with `201 Created` (`capacity: 1`) due to Python/Pydantic bool-to-int coercion.
  - `POST /api/events` with `"date_time": "20261220"` (missing time) succeeded with `201 Created` because Python's `datetime.fromisoformat` accepts compact date-only strings, which breaks the UI's `<input type="datetime-local">` edit form.
  - `POST /api/events/{id}/rsvps` accepted malformed emails like `user@bad..domain.com` and `..user@example.com` with `200 OK`.
- **How it was fixed:** **Fixed by hand (commit `4df989d`).** Added a `mode="before"` boolean guard on `capacity`, enforced a strict `DATETIME_REGEX` (`YYYY-MM-DDTHH:MM...`) plus calendar validation, and hardened both backend (`main.py`) and frontend (`static/app.js`) email validation against consecutive/leading/trailing dots and invalid domain labels.

### Issue 5 - Import-Time DB Side-Effect, Hardcoded DB Path, and Missing SQLite Concurrency Pragmas (Reliability / Config Gap)
- **What went wrong:** `main.py` hardcoded `DB_PATH = BASE_DIR / "events.db"` with no environment variable support, called `init_db()` at module import time (polluting the repo with `events.db` on import/test), and opened SQLite connections without `WAL` mode or `busy_timeout`, risking `database is locked` errors under parallel `BEGIN IMMEDIATE` traffic.
- **How it was fixed:** **Fixed by hand (commit `4df989d`).** Added `EVENT_RSVP_DB_PATH` and `EVENT_RSVP_SEED_DEMO` environment variables with `.env.example`, moved initialization to lazy/lifespan startup so imports stay side-effect-free, and enabled `PRAGMA journal_mode = WAL` + `PRAGMA busy_timeout = 5000` + `timeout=10.0`.

### Issue 6 - Machine-Specific Path Leaked in Generated README, Lint Errors, and Missing Automated Tests (Docs / Quality Gap)
- **What went wrong:** The generated `README.md` leaked a local machine path (`/Users/.../venv/bin/uvicorn`), omitted environment variable documentation, left 3 `ruff` errors in `main.py` (unused `cursor` variable, legacy `timezone.utc` and `typing.Iterator`), and shipped zero automated tests.
- **How it was fixed:** **Fixed by hand (commit `4df989d` + docs commit).** Fixed all `ruff` and `black` checks, rewrote `event-rsvp/README.md` with clean prerequisites/install/env/run instructions, and added a 13-test `pytest` suite (`event-rsvp/test_main.py`) including a 10-thread concurrent RSVP capacity stress test (all 13 passing; see [`evidence/pytest-after.txt`](evidence/pytest-after.txt)).

---

## 3. What I Learned

Generating the Event RSVP app produced a working UI and CRUD API in under three minutes - far faster than writing 1,300+ lines of boilerplate by hand - but the first pass hid subtle validation bypasses, a public email-scraping leak, and a race-condition UX bug that only surfaced when I actively tried to break the app. Re-prompting worked well for localized UI polish once I diagnosed the root cause, whereas strict security, validation, and concurrency invariants were faster and more reliable to harden directly in code with deterministic regression tests. If this app had to **improve itself** with minimal human input, the first thing to break would be silent invariant regressions - for example, an autonomous refactor accidentally weakening transactional capacity locking, leaking plaintext attendee emails again, or introducing an incompatible SQLite schema change while keeping happy-path clicks green. To prevent that, I would put a non-modifiable, out-of-band verification gate in front of every self-generated change: an immutable contract + concurrency test suite (`pytest`), static security/lint checks (`ruff`, `semgrep`), and a schema-migration rollback check that blocks deployment whenever any invariant fails.
