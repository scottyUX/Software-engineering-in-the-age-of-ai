# Event RSVP — Test Report (Week 9)

Environment: macOS (Apple M2), Node 22, `npm run dev` (Vite) at http://localhost:5173,
live Bolt Database (Supabase). Browser tests were run with Claude's built-in browser
(automated clicks and form input on the real UI). API-level tests used the app's own
Supabase client (`/src/lib/supabase.ts`, anon key) from the browser console, the same
access any visitor has. Test data uses events prefixed `W9 QA` (safe to delete). The
pre-existing "Software Engineering Workshop" record was not modified.

Legend: **PASS**, **FAIL** (bug confirmed), **NOT RUN** (not executed), **BLOCKED** (could not be executed with the available tools/access).

## Phase 1 — Original Bolt-generated version (before fixes) — 2026-12-13

### Static checks
| Check | Result |
|---|---|
| `npm run typecheck` | PASS |
| `npm run lint` | PASS |
| `npm run build` | PASS |
| Unit / integration tests | NOT RUN: no test script or tests were generated |

### Event CRUD
| ID | Scenario | Expected | Actual | Status |
|---|---|---|---|---|
| C1 | Create event (W9 QA Capacity Test, cap 2) | Saved, redirected to list | Saved, shown in list "0 / 2 going" | PASS |
| C2 | View list | All events with counts | Events listed with "X / Y going" | PASS |
| C3 | Event detail page | Title, description, date, location, count | All shown | PASS |
| C4 | Edit event (location) | Saved, detail updated | "Istanbul (edited)" shown | PASS |
| C5 | Delete: confirm → Cancel | Nothing deleted | Stayed on event page, event kept | PASS (confirm() stubbed to return false) |
| C6 | Delete: confirm → OK | Event and its RSVPs deleted | Redirect to `/`; 0 event rows, 0 RSVP rows left (cascade) | PASS (confirm() stubbed to return true) |
| C7 | Open deleted event URL | "Not found" message | "This event could not be found. It may have been deleted." | PASS |
| C8 | Open `/events/not-a-uuid` | "Not found" message | "Could not load this event. Please try again." (misleading, because retrying can never work) | FAIL (low, ISSUE-04) |

Note: the native `window.confirm` dialog itself was not clicked by a human, because a native dialog blocks browser automation. The confirm/cancel code paths were exercised by stubbing `window.confirm`.

### RSVP (event capacity 2)
| ID | Scenario | Expected | Actual | Status |
|---|---|---|---|---|
| R0 | Submit empty RSVP | Name + email errors | "Please enter your name." / "Please enter your email address." | PASS |
| R0b | Invalid email `not-an-email` | Email error | "That email address does not look right." | PASS |
| R1 | Test User 1, test1@example.com, Yes | Accepted | "You're on the list!", 1 / 2 | PASS |
| R2 | Test User 2, test2@example.com, Yes | Accepted | 2 / 2, "Event full" badge | PASS |
| R3 | Test User 3, test3@example.com, Yes | Rejected, "Event full" | "Event full — this event has reached its capacity.", count stays 2 / 2 | PASS |
| R4 | Test User 3, No, while full | Accepted | "Thanks for letting us know.", "Not going" | PASS |
| R5 | Test User 1 as `TEST1@Example.com`, No (yes→no, different case) | Updates existing row | "Your response was updated.", 1 / 2, no duplicate | PASS |
| R6 | Test User 3 no→yes into freed spot | Accepted | "Your RSVP has been updated.", 2 / 2 | PASS |
| R7 | Test User 1 no→yes while full | Rejected | "Event full — …", stays 2 / 2 | PASS |
| R8 | **Two tabs**, capacity 1, both open at 0 / 1, both submit Yes (UI only) | 2nd rejected | Both accepted → **"Event full — 2 / 1 going"** | **FAIL (ISSUE-01)** |
| R9 | **3 concurrent Yes** inserts + 1 direct API insert, capacity 2 | Max 2 accepted | All 4 accepted (no errors) | **FAIL (ISSUE-01)** |
| R10 | Same email in a different case via API (`RACE1@EXAMPLE.COM`) | Rejected / merged | Second row created; event reached **5 / 2 going** | **FAIL (ISSUE-03)** |

### Validation
| ID | Scenario | Expected | Actual | Status |
|---|---|---|---|---|
| V1 | Empty create form | Errors for title, date, capacity, location | All 4 errors shown | PASS |
| V2 | Whitespace-only title and location (UI) | Rejected | "Please enter a title…", "Please enter a location." | PASS |
| V3 | Capacity -1 / 0 / 2.5 | Rejected | "Capacity must be a whole number of at least 1." | PASS |
| V4 | Whitespace-only attendee name via API | Rejected by DB | Accepted (name `"   "` stored) | FAIL (low, covered by ISSUE-03 migration) |
| V5 | Lower capacity below current yes count (2 going → capacity 1) | Rejected with message | Saved; event shows **"2 / 1 going"** | **FAIL (ISSUE-02)** |
| V6 | Invalid date | Rejected | `datetime-local` input prevents free text in the UI; covered by unit test | PASS (unit test) |

### Persistence
| ID | Scenario | Expected | Actual | Status |
|---|---|---|---|---|
| P1 | Reload list page in a new tab | Data still there | All events and counts present | PASS |
| P2 | RSVPs after navigation/reload | Kept | Kept | PASS |
| P3 | Dev-server restart | Data kept (stored in Supabase, not in memory) | Not restarted during the session; data lives in the remote DB | NOT RUN |

### Security / edge cases
| ID | Scenario | Result | Status |
|---|---|---|---|
| S1 | XSS: `<img onerror>` in title, `<script>` in description, HTML in attendee name | Rendered as plain text by React; `document.title` unchanged; 0 injected `img`/`script`/`b` nodes | PASS |
| S2 | SQL injection | All queries go through supabase-js/PostgREST with parameters; no raw SQL is built from user input | PASS (code review) |
| S3 | Unauthorized create/edit/delete | Anyone with the link (or the public anon key) can create, edit and delete any event. RLS policies are `USING (true)`. Confirmed: anon client deleted an event (C6) | FAIL (design gap, documented, not fixed: needs auth) |
| S4 | Attendee emails exposed | `rsvps` is world-readable via the anon key (SELECT policy `USING (true)`), so all attendee emails are public | FAIL (privacy gap, documented, not fixed) |
| S5 | Secrets in client code | Only `VITE_SUPABASE_URL` + anon (public) key; no `service_role`; `.env` git-ignored | PASS |
| S6 | Concurrent RSVPs exceed capacity | See R8/R9 | FAIL (ISSUE-01) |

## Phase 2: Fixed version (after fixes) — 2026-12-13

Code fixes: AI-assisted code-level fixes (Claude) in `src/`, plus a new migration
`supabase/migrations/20261213160000_enforce_rsvp_rules.sql`. The migration was applied
to the live Bolt Database by re-prompting Bolt (prompt #3, `docs/bolt-prompt-3-migration.md`). Bolt
recorded it as `20261213153806_20261213160000_enforce_rsvp_rules.sql` and reported that
all 7 objects exist (2 triggers, 2 functions, 3 constraints). Bolt said it could not
write the file into its own project, so `supabase/migrations/` in this repository is the
source of truth.

**Timeline (UTC, 2026-12-13).**
1. About 15:23: a live check showed the new database rules were **not active yet**. 5 concurrent
   "yes" RSVPs were all accepted on a capacity-2 event, and the event "W9 QA After-Fix API Test"
   ended up at 7 / 1. These are "before" results, even though the event's description says
   "post-migration".
2. Next, prompt #2 (verification, `docs/bolt-prompt-2-verification.md`) was sent to Bolt to check
   whether the objects existed. Its result is not recorded here.
3. Then prompt #3 (migration, `docs/bolt-prompt-3-migration.md`) was sent. Bolt's migration record
   has the timestamp 15:38:06 UTC, and Bolt reported that all 7 objects exist.
4. After that, every "after" result below was produced. The pre-activation data was left in place,
   so "W9 QA After-Fix API Test" still shows 7 / 1.

### Automated checks (clean copy of the repository, `npm ci`)
| Check | Result |
|---|---|
| `npm run typecheck` | PASS |
| `npm run lint` | PASS |
| `npm test` (Vitest) | PASS, 41/41 (2 files: 26 unit, 15 database) |
| `npm run build` | PASS |
| Real-concurrency test (`docs/evidence/concurrency-test.mjs`, PostgreSQL 19, separate connections) | Before: 10/10 accepted on capacity 2 (overbooked). After: 2 accepted / 8 `event_full`; 25 clients on capacity 5 → 5 accepted / 20 `event_full`. PASS |

Outputs: `docs/evidence/02-after-fix-checks.txt`, `docs/evidence/03-concurrency-test.txt`.

One Vitest database test was flaky in its first version: it assumed the "oldest" duplicate
wins, but PGlite can give two rows the same `created_at`, so ordering then falls back to the
UUID. The migration was safe either way (exactly one row normalized, none deleted). The test
was rewritten to check that property, then passed 3 runs in a row.

### Live database (API level, app's own anon client) — new event "W9 QA Post-Migration API Test", capacity 2
| ID | Scenario | Expected | Actual | Status |
|---|---|---|---|---|
| A1 | 5 concurrent "yes" inserts | 2 accepted | 2 `ok`, 3 `event_full` | PASS |
| A2 | Direct API "yes" when full | Rejected | `23514 event_full: … capacity of 2` | PASS |
| A3 | "No" when full | Accepted | Accepted | PASS |
| A4 | Same email, upper case + spaces | Rejected as duplicate | `23505 duplicate key … rsvps_event_id_email_key` | PASS |
| A5 | Email `"  Mixed.Case@Example.COM "`, name `"  Mixed Case  "` | Stored normalized | `mixed.case@example.com`, `Mixed Case` | PASS |
| A6 | Whitespace-only attendee name / event title / location | Rejected | `rsvps_name_not_blank`, `events_title_not_blank`, `events_location_not_blank` | PASS |
| A7 | Capacity 2 → 1 with 2 going | Rejected | `23514 capacity_below_attendees: 2 people are already going` | PASS |
| A7b | Capacity → 2 (equal), → 3, → 2 | Allowed | All OK | PASS |
| A8 | yes→no; no→yes into freed spot; no→yes when full; yes→yes rename | ok; ok; rejected; ok | ok; ok; `event_full`; ok | PASS |
| A9 | Original constraints: capacity 0, status "maybe" | Rejected | `23514`, `23514` | PASS |

### Live UI regression (fixed frontend + migration) — event "W9 QA Regression UI", capacity 2
| ID | Scenario | Expected | Actual | Status |
|---|---|---|---|---|
| U1 | Empty create form; whitespace title + capacity 2.5 | Field errors | All 4 errors; then title + capacity errors | PASS |
| U2 | Create event via form | Saved, listed | Listed "W9 QA Regression UI" | PASS |
| U3 | Test User 1 Yes / Test User 2 Yes / Test User 3 Yes | ok / ok / "Event full" | 1 / 2 → 2 / 2 → "Event full — this event has reached its capacity." | PASS |
| U4 | **Stale tab** still showing "0 / 2", submits Yes after the event is full | Rejected, view refreshed | "Event full — …" shown, page reloaded to "2 / 2", RSVP not stored | PASS (ISSUE-01 fixed) |
| U5 | Test User 3 No while full | Accepted | "Thanks for letting us know." | PASS |
| U6 | `"  TEST1@Example.com "` → No | Updates Test User 1 | "Your response was updated.", 1 / 2, no duplicate | PASS |
| U7 | Test User 3 no→yes into freed spot | Accepted | 2 / 2 | PASS |
| U8 | Test User 1 no→yes when full | Rejected | "Event full — …" | PASS |
| U9 | Edit form with current count (2 going), capacity 1 | Client-side error | "Capacity can't be lower than the 2 people already going." (tested before the migration, on W9 QA Capacity Test) | PASS |
| U10 | Edit form opened when 1 going, another tab makes it 2, then save capacity 1 | Server rejects, friendly message | "Capacity can't be lower than the number of people already going." (server-path message) | PASS (ISSUE-02 fixed) |
| U11 | Edit capacity 3 + location | Saved | "Istanbul (edited)", "2 / 3 going" | PASS |
| U12 | Delete (confirm → Cancel, then OK) on "W9 QA Delete Test" with 1 RSVP | Kept, then deleted with cascade | Stayed; then redirect `/`, 0 event rows, 0 RSVP rows | PASS (confirm() stubbed) |
| U13 | Open deleted event | Not found | "This event could not be found…" | PASS |
| U14 | `/events/not-a-uuid` | Not found | "This event could not be found…" | PASS (ISSUE-04 fixed) |
| U15 | Reload list in another tab | All data present | All events and counts present | PASS |
| P3 | Restart dev server, data still there | Data kept | Not restarted during the session | NOT RUN |

### Existing data after the migration
- "Software Engineering Workshop" unchanged (0 / 2, no RSVPs).
- All pre-migration test rows are still present. Pre-existing over-capacity test events keep
  their counts (5 / 2, 2 / 1, 7 / 1) but accept no new "yes".
- Case-variant duplicates were kept: `race1@example.com` + `RACE1@EXAMPLE.COM`, and
  `after1@example.com` + `"  AFTER1@EXAMPLE.COM "`. The non-conflicting `"  Mixed.Case@Example.COM "`
  was normalized to `mixed.case@example.com`, as designed.

### Test data left in the live database
Events created for testing (titles start with `W9 QA`, except one whose title is only spaces,
created before the migration as evidence for the "blank title" bug): W9 QA Capacity Test,
W9 QA API Test, W9 QA Two-Tab Test, W9 QA After-Fix API Test (its description says
"post-migration" but it was actually run before the migration became active), `"   "` (blank
title), W9 QA blank loc, W9 QA Post-Migration API Test, W9 QA Regression UI. W9 QA XSS and
W9 QA Delete Test were deleted by the delete tests. All attendee data is fictional (`@example.com`).

### Not fixed (documented limitations)
- S3: No authentication. Anyone can create, edit and delete any event.
- S4: All attendee emails are readable with the public anon key.
- A case-variant duplicate that existed before the migration (e.g. `RACE1@EXAMPLE.COM`) is
  kept. Any later update to that row fails with a unique-key error, because the trigger
  normalizes the email. The UI never updates that row (it matches the lower-case row first).

## Final Dependency Security Check

- Initial npm audit: 17 vulnerabilities.
- Ran npm audit fix without --force.
- Final production dependency audit: 0 reported vulnerabilities.
- Development dependencies: 15 remaining vulnerabilities
  (2 low, 10 moderate, 1 high, 2 critical).
- Breaking dependency upgrades were deferred.
- Regression tests after the update: 41/41 passed.
- Typecheck: PASS.
- Lint: PASS with a TypeScript compatibility warning.
- Build: PASS.
