# Week 9 — Generate & Critique: Event RSVP

Aymen Slimani — 2309115361

App: [`event-rsvp/`](event-rsvp/). Generated with bolt.new (React + Vite + Tailwind + Supabase), exported, then evaluated and fixed by hand.

## Prompts and iterations

- Starting prompt: the course spec in [`starter/PROMPT.md`](starter/PROMPT.md), pasted unchanged.
- Iterations: **1**. The first generation met the scope, so I made no follow-up prompts and did all the fixes by hand.

What Bolt produced: event CRUD with modals, an event detail page with an RSVP form and guest list, a progress bar for yes-count vs. capacity, search and a "has open spots" filter, and seeded sample events, including one that is already full. It also put the capacity check in a Postgres function (`submit_rsvp`) instead of only in the UI. It did the right thing in principle, then left a back door open (issue 1).

## Issues found and fixed

All of them were fixed **by hand**, not by re-prompting Bolt. The new SQL is in `supabase/migrations/20261212160000_lock_down_rsvps.sql`.

### 1. Capacity can be bypassed (security / core-requirement bug)
Bolt's notes said capacity is "enforced server-side so it can't be bypassed". That is not true. The migration gives the `anon` role direct `INSERT/UPDATE/DELETE` on `rsvps`, with RLS policies of `WITH CHECK (true)`. The anon key is shipped in the browser bundle, so anyone can skip `submit_rsvp()` and write rows directly.

**Proof (against the live database, using only the public anon key):** on "Spring Networking Night" (capacity 2, already 2/2):
```
via RPC (app path):     EVENT_FULL: Sorry, this event is full.
direct insert bypass:   SUCCEEDED
yes count now:          3 / 2
```
(I deleted the test row afterwards.)
**Fix:** drop the anon insert/update/delete policies and revoke those grants. Every RSVP write now has to go through the `SECURITY DEFINER` function, which validates the input and checks capacity.

### 2. Every guest's email is public (privacy)
`rsvps` had `SELECT USING (true)` on every column, and the guest list displayed each attendee's email. Anyone could download the emails of every guest at every event. The same script read them back with only the anon key.
**Fix:** a column-level grant, so anon can read `id, event_id, attendee_name, status, created_at` but not `attendee_email`. I removed the email from the guest-list UI and from the queries (`fetchEvent`, `fetchRsvps` now return a `PublicRsvp` type without the email). Updating your own RSVP by email still works, because the function can see the column.

### 3. Race condition on the last spot
Bolt's own comment admits it: two simultaneous "yes" submissions can both count `yes < capacity` and both get in.
**Fix:** `SELECT ... FROM events ... FOR UPDATE` in `submit_rsvp`. RSVPs for the same event are now serialized while the capacity check runs, and different events don't block each other.

### 4. Lint failed out of the box (minor)
`npm run lint` failed with 3 errors (unused `EMAIL_RE`, `isFull`, `MapPin`). I removed them. `lint`, `typecheck` and `build` are now all clean.

Not fixed (documented): there is no login, so anyone can edit or delete any event. The prompt didn't ask for auth. Adding Supabase Auth with an `owner_id` on events would be the next step.

## What I learned

Generating the app took minutes, and the UI was better than what I would have built by hand in the same time. The cost was that I had to read the database layer line by line to trust it. The most dangerous bug was in code that *looked* correct and even came with a comment claiming it was secure, so the generator's own description of its work can't be taken as evidence. Building by hand is slower, but you know which assumptions you made. With generated code, you have to dig them up. If this app had to improve itself with minimal human input, the first thing to break would be the permissions: a self-improving loop that optimizes for "feature works" would happily add `USING (true)` policies to make errors go away. The guardrail I'd add is an automated check that runs on every change and fails the build if a request with only the anon key can break an invariant (overbooking an event, reading emails). That way a human reviews any change to the security model.
