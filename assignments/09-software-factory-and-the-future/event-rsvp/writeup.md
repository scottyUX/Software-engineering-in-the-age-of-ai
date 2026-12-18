# Week 9 Writeup — The Software Factory: Generate & Critique

**Student:** OMAR DIAB - 220911379 · **Generator:** bolt.new (free plan, Bolt Database /
Supabase backend) · **App:** RSVPly, React + TypeScript + Vite + Tailwind + Supabase

## 1. Prompts and iterations

**Prompt 1 (generation)** was the course spec from `starter/PROMPT.md`, pasted as one
paragraph without changes:

> Build a small Event RSVP web app. Entities: Event (title, description, date/time,
> location, capacity integer); RSVP (attendee name, email, status yes/no, linked to an
> event). Features: create, view, edit, and delete events (CRUD). On an event page, a
> visitor can RSVP yes or no with their name and email. Enforce capacity: block new yes
> RSVPs once the event is full; show "Event full". Show a live count of yes RSVPs vs.
> capacity on each event. Basic validation (required fields, valid email) and friendly
> error messages. Tech: any modern full-stack default you prefer. Persistent storage (a
> database or file store). A clean, simple UI that surfaces: list of events, event detail
> + RSVP form, and a "create event" form. Deliverable: a running app with clear
> instructions to run it locally.

Bolt chose a Vite/React frontend with its built-in Supabase database. It wrote one
migration (tables, RLS policies, capacity check in the RSVP insert policy) and five
components. It reported that it had tested capacity: "the second 'yes' was rejected
exactly as intended". The app met the minimum scope on the first try, so I did not
re-prompt for features.

**Prompt 2 (fix)** came after my review. It listed the four database bugs below and
pasted my fix migration, asking Bolt to "apply EXACTLY this SQL as a new migration …
without changing any frontend files". Bolt applied the migration to its database
unchanged, except for a comment header that its tooling requires. It then ran its own
SQL checks, which passed.

**Total: 2 prompts.** The first generated the app; the second applied a fix I wrote by
hand. The commit history separates the unmodified export (first commit) from my changes.

## 2. Issues found and how each was fixed

Bolt's original migration fails 6 of the 7 tests in `supabase/tests/run_capacity_tests.sh`.
With the fix, all 7 pass. Run it with `original` to check Bolt's version.

### Issue 1: capacity counted across ALL events (bug), fixed by hand
The RSVP insert policy contained:
```sql
SELECT count(*) FROM rsvps r WHERE r.event_id = event_id AND r.status = 'yes'
```
Inside the subquery, the bare `event_id` resolves to `r.event_id`, the nearest table in
scope, not to the new row. The filter is therefore `r.event_id = r.event_id`, which is
always true, so the policy counts yes RSVPs in the whole table. **Reproduced:** with 2
yes RSVPs on a 100-seat conference, the first yes on an empty 2-seat dinner was rejected.
Bolt's own test missed this because it used only one event.
**Fix:** the capacity check moved into a `BEFORE INSERT OR UPDATE` trigger
(`enforce_rsvp_capacity`), which counts with `r.event_id = NEW.event_id`.

### Issue 2: "Event full" could never be shown (bug/UX), fixed by hand
A failed RLS `WITH CHECK` can only raise the generic `new row violates row-level security
policy`. The frontend looked for "event full" in the message, so a full event showed
*"Something went wrong. Please try again in a moment."* The migration's comment claims
the policy returns 'Event full', which is not possible with RLS.
**Fix:** the trigger raises `Event full`, and `src/lib/api.ts` maps it to *"Event full:
sorry, no more 'yes' spots are left. You can still RSVP 'no'."* Screenshot:
`docs/event-full-after-fix.jpg`. The page was opened before another visitor took the last
seat, and the stale form shows the correct message.

### Issue 3: race condition lets an event go over capacity (bug), fixed by hand
Even with the count fixed, an RLS check reads only committed rows. Two "yes" RSVPs that
arrive at the same time both see a free seat and both pass. **Reproduced:** two
concurrent sessions each took the single seat of a 1-seat event, leaving 2 yes RSVPs. The
generated comment claimed "concurrent RSVPs cannot exceed capacity", which is false.
**Fix:** the trigger first runs `SELECT capacity … FROM events WHERE id = NEW.event_id
FOR UPDATE`. That lock makes concurrent yes RSVPs for one event wait in turn, so the
second one sees the first and gets "Event full". Test 5 checks this.

### Issue 4: live count did not update after an RSVP (spec gap), fixed by hand
The spec asks for a live yes-vs-capacity count. After a successful RSVP, `EventDetail`
only set a success message and never refetched. The count, the progress bar and "Who's
coming" stayed stale until the visitor left the page. **Fix:** `EventDetail` refetches the
event after every RSVP attempt, success or error. It shows the spinner only when the
event changes, so the form's messages stay visible. Screenshot:
`docs/live-count-after-fix.jpg`. The count went from 1 of 2 to 2 of 2, and the event
flipped to "Event full" without a reload.

### Smaller issues, also fixed by hand
- **Capacity could be lowered below the current yes count**, leaving an event over
  capacity for good. A trigger on `events` now rejects that with a clear message.
- **Emails were lower-cased only in the browser.** Anyone calling the API directly could
  RSVP twice as `A@x.com` and `a@x.com` and get past the one-RSVP-per-email rule. The
  trigger now trims and lower-cases the email and checks its format in the database.
- **Lint failed** on Bolt's code (`RsvpStatus` imported but unused).
- **No README.** The prompt asked for local-run instructions, but the export had none.
  I wrote `README.md` (prerequisites, env, database setup, run, tests).

### Found but not fixed (out of scope)
There is no authentication: the generated RLS policies give the public `anon` role full
CRUD. Anyone with the page can delete every event, or overwrite another person's RSVP by
typing their email. Every attendee's email is shown publicly in "Who's coming". Fixing
this properly needs sign-in for organizers and attendees, which changes the spec. It is
the first thing I would do before real use.

**Verification:** I checked everything on a local Postgres 18 copy (the test script)
and on the live Bolt database through the app's own client. I ran the app locally with
`npm run dev`, and both screenshots come from that run. All test events were deleted
afterwards. `npm run lint`, `npm run typecheck` and `npm run build` pass.

## 3. What I learned
Generating was much faster than building: in a few minutes Bolt produced a tidy,
good-looking app that covered every listed feature. Writing that by hand would take me an
afternoon. The time saved moved into review. The most serious bug (Issue 1) was one
unqualified column name inside a policy, which looked right and passed the generator's
own test, because that test used a single event. The generator's confident claims
("verified", "concurrent RSVPs cannot exceed capacity") were wrong exactly where the logic
was subtle. Generated code therefore needs the same scrutiny as a stranger's pull request,
plus tests the generator did not write. If this app had to improve itself with little
human input, the database rules would break first. An agent that "fixes" a failing RSVP
by loosening a policy, or that only tests the happy path, would quietly let events
overfill or expose data. The guardrail I would add is a fixed, human-owned test suite
(like `run_capacity_tests.sh`, with multi-event and concurrency cases) that every
automated change must pass. Migrations that touch RLS, grants or triggers would also need
human approval before they apply.
