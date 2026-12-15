# Week 9 Write-up — The Software Factory: Generate & Critique

**Student:** Gizem Sel
**App:** Event RSVP (`event-rsvp/`)
**Generator:** [bolt.new](https://bolt.new/) · **Review and fixes:** AI-assisted with Claude (Anthropic)

## 1. Project overview

The goal this week was to generate a full app with an AI app platform and then
evaluate and fix what it produced. I used Bolt.new to generate an Event RSVP app
from the course's starter prompt. Organizers can create, edit and delete events,
and visitors can RSVP yes or no with their name and email. "Yes" RSVPs are
limited by the event's capacity.

Bolt generated a React 18 + TypeScript + Vite app styled with Tailwind CSS. For
storage it used Supabase (PostgreSQL), which Bolt provisions as "Bolt Database".
I exported the code into this repository and used Claude for the review. Claude
ran the app, tested it in a browser, found four real problems and wrote the fixes.
I directed the work, sent the prompts to Bolt and made the decisions, such as
applying the database change through Bolt. One generated version was used, as
the assignment requires.

## 2. Bolt.new generation process

1. I pasted the specification from `starter/PROMPT.md` into Bolt.new (prompt #1 below).
2. Bolt generated the app, set up the Bolt Database with one migration
   (`supabase/migrations/20261213113421_create_events_and_rsvps.sql`), and opened a preview.
3. I created a first event in the preview ("Software Engineering Workshop",
   20 December 2026, 14:00, Istanbul, capacity 2) and checked that it appeared in the list.
   Bolt also pointed out that the app has no login, so anyone with the link can
   change or delete events.
4. The first generated version already covered the whole minimum scope, so I did
   not send any follow-up prompt before exporting. I downloaded the project as a ZIP,
   and Claude placed it in `event-rsvp/`.
5. After the review, I sent two more messages to Bolt:
   - prompt #2, a verification query to check whether the new database rules existed;
   - prompt #3, which applied the database part of the fixes to the live Bolt Database.

### Prompt #1: generation (sent unchanged from `starter/PROMPT.md`)

```text
Build a small **Event RSVP** web app.

**Entities**
- `Event`: title, description, date/time, location, capacity (integer).
- `RSVP`: attendee name, email, status (`yes` / `no`), linked to an event.

**Features**
- Create, view, edit, and delete events (CRUD).
- On an event page, a visitor can RSVP `yes` or `no` with their name and email.
- Enforce capacity: block new `yes` RSVPs once the event is full; show "Event full".
- Show a live count of `yes` RSVPs vs. capacity on each event.
- Basic validation (required fields, valid email) and friendly error messages.

**Tech**
- Any modern full-stack default the generator prefers.
- Persistent storage (a database or file store).
- A clean, simple UI that surfaces: list of events, event detail + RSVP form, and a
  "create event" form.

**Deliverable**
- A running app with clear instructions to run it locally.
```

### Prompt #2: verification (diagnostic only)

Sent before prompt #3, after a live test showed that the new rules were not active
in the database yet. The full text is in
[`docs/bolt-prompt-2-verification.md`](docs/bolt-prompt-2-verification.md). It asked
Bolt to run this read-only query and report the raw result and the project URL
(without keys):

```sql
SELECT 'trigger' AS kind, tgname AS name FROM pg_trigger
WHERE tgname IN ('rsvps_enforce_rules','events_enforce_capacity_floor')
UNION ALL
SELECT 'function', proname FROM pg_proc
WHERE proname IN ('enforce_rsvp_rules','enforce_event_capacity_floor')
UNION ALL
SELECT 'constraint', conname FROM pg_constraint
WHERE conname IN ('events_title_not_blank','events_location_not_blank','rsvps_name_not_blank');
```

This message did not change code or data.

### Prompt #3: fix iteration (apply the database migration)

The full prompt, including the complete SQL, is in
[`docs/bolt-prompt-3-migration.md`](docs/bolt-prompt-3-migration.md). In short, it asked Bolt to:

- apply `20261213160000_enforce_rsvp_rules.sql` exactly as written;
- not change any source files and not delete any existing rows;
- confirm that the 2 triggers, 2 functions and 3 constraints exist, and report any error exactly.

Bolt replied that the migration was applied (record
`20261213153806_20261213160000_enforce_rsvp_rules.sql`), that no source files
were changed, that no rows were deleted, and that all 7 objects exist. Bolt
could not write the migration file into its own project, so the file in
`supabase/migrations/` in this repository is the source of truth. Bolt's answer was
not taken on trust: the live tests were run again afterwards (section 5).

### Iterations

**3 messages to Bolt in total, but 2 development iterations.**

| # | Message | Development iteration? |
|---|---|---|
| 1 | Generation prompt (spec from `starter/PROMPT.md`) | Yes: iteration 1 (generate the app) |
| 2 | Verification query | No: it only checked the database state |
| 3 | Migration fix prompt | Yes: iteration 2 (fix the database rules) |

The generated app met the minimum scope after the first prompt. The fix prompt was needed
because the database rules had to be changed in the live Bolt Database. The app's anon key
cannot change the database schema, and I had no admin access to the Bolt Database outside
Bolt. The frontend fixes were made in this repository, not through Bolt.

## 3. Generated code evaluation

**What Bolt got right**

- It covered all of the required scope on the first prompt: event CRUD, a detail page,
  an RSVP form with Yes/No, an "Event full" message, an "X / Y going" count, validation
  with friendly messages, and persistent storage.
- The structure is clean and small: three pages, one UI component file and a typed Supabase client.
- It used parameterized database access (supabase-js), so there is no SQL injection risk in the app code.
- React escapes text output. `<script>` and `<img onerror>` payloads were tested and none of them ran.
- Typecheck, lint and build all passed on the generated code.
- The database already had useful constraints: `capacity > 0`, `status IN ('yes','no')`,
  `UNIQUE (event_id, email)`, and `ON DELETE CASCADE` from RSVPs to events.
- Bolt left a `.bolt/memory.md` file that lists its own decisions, such as having no authentication
  (but see the capacity claim below).

**What Bolt got wrong or left incomplete**

- The most important rule of the app, capacity, was only enforced in the browser.
  The migration's own comment says so. However, `.bolt/memory.md` claims capacity is
  enforced "server-side/database-level", which is not true. This shows why
  generated documentation must be checked against the code.
- There were no automated tests at all. There was no `test` script.
- The README had run instructions but no environment variable or database setup section.
- There is no authentication, and attendee emails are readable by anyone. Bolt
  mentioned the first point, but the app does nothing about it.

## 4. Issues found and how each was fixed

All four issues were reproduced on the **live** app before fixing them (the full
evidence is in [`docs/test-report.md`](docs/test-report.md)). The code changes were
**AI-assisted code-level fixes made with Claude**: Claude wrote the changes and ran
the tests while I directed the work. I did not write these changes by hand. The
database part of ISSUE-01, 02 and 03 was then applied to the live database by
**re-prompting Bolt** (prompt #3).

### ISSUE-01: Capacity can be exceeded (High)

- **Where:** `src/pages/EventDetail.tsx` (`handleSubmit`) and the original migration.
- **Problem:** Before inserting, the page counts the "yes" RSVPs that were loaded when
  the page opened. Nothing in the database checks capacity.
- **Reproduce:**
  1. Open an event with capacity 1 in two tabs. Both show "0 / 1".
  2. Send a Yes in each tab. Both are accepted and the event shows **"2 / 1 going"**.
  3. Through the public API, 3 concurrent inserts plus 1 direct insert on a
     capacity-2 event were all accepted.
- **Expected:** At most `capacity` people can be "yes". Extra requests get "Event full".
- **Root cause:** The capacity check lived only in the client and used stale state.
  There was no database constraint and no locking.
- **Fix:**
  - New migration `20261213160000_enforce_rsvp_rules.sql`. A `BEFORE INSERT OR UPDATE`
    trigger on `rsvps` locks the event row (`SELECT … FOR UPDATE`), counts the current
    "yes" rows and raises `event_full` if the event is full.
  - The function is `SECURITY DEFINER`, so the count still sees every row if RLS is tightened later.
  - The page maps that error to "Event full — this event has reached its capacity."
    and reloads the event so the user sees the real count.
- **Why this fix:** The database is the only place every client goes through. The row
  lock makes concurrent requests for the same event wait for each other, so they cannot
  both see a free spot.
- **Before / after:**

  | Scenario | Before | After |
  |---|---|---|
  | Two-tab test | 2 / 1 | Stale tab shows "Event full" and refreshes to 2 / 2 |
  | 5 concurrent API inserts, capacity 2 | 5 accepted | 2 accepted, 3 `event_full` |
  | Real PostgreSQL, 10 connections, capacity 2 | 10 accepted | 2 accepted |
  | Real PostgreSQL, 25 connections, capacity 5 | not run | 5 accepted |

- **Regression tests:** `tests/db.test.ts`, `docs/evidence/concurrency-test.mjs`, and
  `wouldExceedCapacity` / `rsvpErrorMessage` in `tests/rsvp.test.ts`.

### ISSUE-02: Capacity can be lowered below the number of attendees (Medium)

- **Where:** `src/pages/EventForm.tsx` (`validate`) and the `events` table.
- **Reproduce:** An event with 2 "yes" RSVPs could be edited to capacity 1. The page
  then showed "Event full — 2 / 1 going".
- **Expected:** The edit is rejected with a clear message.
- **Root cause:** Validation only checked that capacity is a whole number ≥ 1. It never
  compared capacity with the current attendee count.
- **Fix:**
  - `validateEventForm()` (new, in `src/lib/eventValidation.ts`) also receives the current
    "yes" count when editing.
  - The migration adds a `BEFORE UPDATE OF capacity` trigger that raises
    `capacity_below_attendees`. The form shows that as a field error.
- **Before / after:**
  - Before: saved as 2 / 1.
  - After: the client shows "Capacity can't be lower than the 2 people already going."
  - After, with a stale form: the database rejects the save with
    `capacity_below_attendees`, and the form shows "Capacity can't be lower than the
    number of people already going."
  - Equal or higher capacity is still allowed.

### ISSUE-03: Duplicate RSVPs with different email letter case, and blank names (Medium)

- **Where:** `rsvps` table and `EventDetail.tsx`.
- **Reproduce:**
  - Through the API, `race1@example.com` and `RACE1@EXAMPLE.COM` were stored as two RSVPs for the same event.
  - A name made only of spaces was also accepted.
- **Root cause:** The page compares emails case-insensitively, but it inserts the email
  as typed. The database's `UNIQUE (event_id, email)` is case-sensitive. The database
  had no "not blank" checks.
- **Fix:**
  - The trigger stores emails trimmed and in lower case, and trims names. The page also sends normalized emails.
  - New `CHECK … NOT VALID` constraints reject blank names, titles and locations for new or changed rows.
  - Existing data is **not** deleted. In each group of case-variant duplicates, only one
    row is normalized and the others are kept. This avoids a unique-key error during
    the migration (this case was tested on purpose).
- **Before / after:**
  - Before: duplicate accepted.
  - After: `23505 duplicate key`; `"  Mixed.Case@Example.COM "` is stored as `mixed.case@example.com`;
    blank name, title and location are rejected by the new constraints.

### ISSUE-04: Malformed event URL shows a misleading error (Low)

- **Where:** `EventDetail.tsx` (`loadEvent`).
- **Reproduce:** Open `/events/not-a-uuid`. The page said "Could not load this event.
  Please try again.", but retrying can never work.
- **Root cause:** PostgreSQL returns error `22P02` (invalid UUID), and the page treated
  every error as a temporary failure.
- **Fix:** A `22P02` error is now treated as "not found" (`isMalformedIdError`).
- **Before / after:** After the fix, the page shows "This event could not be found.
  It may have been deleted."

### Other changes

- Added Vitest + PGlite with 41 tests, and an `npm test` script.
- Added `.env.example`.
- Rewrote `README.md` with prerequisites, installation, environment variables, database
  setup, migrations, running locally, testing, build and known limitations.

## 5. Test results before and after the fixes

Full tables: [`docs/test-report.md`](docs/test-report.md). Command outputs: `docs/evidence/`.

| Area | Before fixes | After fixes |
|---|---|---|
| Typecheck / lint / build | PASS / PASS / PASS | PASS / PASS / PASS |
| Automated tests | None existed | 41/41 PASS |
| Event CRUD, detail page, delete with confirm | PASS | PASS |
| Single-tab RSVP flow (Test Users 1–3, capacity 2) | PASS | PASS |
| Yes↔No switches, same email in different case (UI) | PASS | PASS |
| Two tabs / concurrent / direct API "yes" over capacity | **FAIL** (2 / 1, 5 / 2) | PASS |
| Lower capacity below attendees | **FAIL** (2 / 1) | PASS |
| Case-variant duplicate email, blank name (API) | **FAIL** | PASS |
| Malformed event URL message | **FAIL** (misleading) | PASS |
| XSS payloads in title, description, name | PASS (escaped) | Not changed by the fixes |
| Data after page reload | PASS | PASS |
| Data after a dev-server restart | NOT RUN | NOT RUN |

Notes:

- The native `window.confirm` dialog was replaced with a stub during automated delete
  tests, because a real dialog blocks browser automation.
- At about 15:23 UTC, a live check showed the new rules were not active yet. After that,
  the verification query (prompt #2) and then the migration prompt (prompt #3) were sent.
  Bolt's migration record time is 15:38 UTC, and all "after" results were produced after
  it. The earlier test data is still in the database and is labelled in the report.

## 6. Known limitations

- **No authentication.** Anyone with the link, or with the public anon key, can create,
  edit and delete any event. Fixing this needs Supabase Auth and organizer-only RLS
  policies, which is a bigger design change than this assignment's scope.
- **Attendee emails are public.** The `rsvps` table is readable by everyone through the anon key.
- **Old duplicates are kept.** Case-variant duplicates created before the migration are
  not merged, to avoid deleting data. A later update to the upper-case row fails with
  a unique-key error. The UI does not touch that row.
- **Pre-migration over-capacity events stay over capacity.** Events that went over
  capacity before the migration (test events only) keep their counts, but accept no new "yes".
- **Untested scenarios.**
  - Restarting the dev server was not tested.
  - The real confirm dialog was not clicked by a person.
  - The app was tested only in one desktop browser.
- **Test data in the live database.** Test events whose names start with "W9 QA" (plus
  one with a blank title) are still in the live database. They are listed in the test report.

## 7. What I learned

Generating the app with Bolt took minutes and covered the whole scope, but the time
saved on writing code went into evaluating and testing it. When I build by hand I know
why each rule is where it is, while here Bolt's own notes said capacity was enforced at
the database level even though it was only checked in the browser. If this app had to improve
itself with minimal human input, I think data integrity would break first: an automated
change could move or remove a rule like the capacity check, and quick happy-path tests
would still pass. The guardrail I would add is a required set of tests that run against
the real database, including concurrent requests, so that no automatic change can be
deployed unless the capacity and duplicate-email tests still pass.

## 8. Conclusion

Bolt produced a working Event RSVP app from a single prompt, and it met the minimum
scope. The review found four real issues. The biggest one was that capacity, the app's
core rule, could be broken by two open tabs or a direct API call. All four were fixed:

- the database part through a Bolt re-prompt (prompt #3) that applied a new migration;
- the rest through AI-assisted code changes in the frontend.

Each fix was verified on the live app and with 41 automated tests. Authentication and
email privacy are still open and are documented as known limitations.
