# Bolt prompts (verbatim)

## Iteration 1 — generate (unmodified starter/PROMPT.md)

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
- A clean, simple UI that surfaces: list of events, event detail + RSVP form, and a "create event" form.

**Deliverable**
- A running app with clear instructions to run it locally.

Result: "Build Event RSVP app with Supabase" (version 1), about 3 minutes. React + Vite +
Tailwind, Bolt Database (Supabase) with 4 migrations, README. Builds cleanly.

## Iteration 2 — fix capacity enforcement (after my anon-key probe)

I tested the backend with the anon key and capacity is NOT actually enforced. On an event
with capacity 1 I got 3 "yes" RSVPs:
1. submit_rsvp skips the capacity check when an existing RSVP switches from "no" to "yes"
   (the UPDATE path returns early).
2. The RLS policies let anon INSERT/UPDATE/DELETE rows in `rsvps` directly via the REST API,
   so anyone can bypass submit_rsvp completely.
3. The count is not race-safe: two concurrent "yes" calls can both pass because nothing
   locks the event row.

Please fix this with a new migration:
- In submit_rsvp, lock the event row first (SELECT ... FROM public.events WHERE id =
  p_event_id FOR UPDATE), then apply the capacity check for BOTH new "yes" RSVPs and
  no->yes switches. Keep SET search_path = ''.
- Make submit_rsvp SECURITY DEFINER and remove the anon/authenticated INSERT, UPDATE and
  DELETE policies and grants on `rsvps`, so the function is the only write path.
- Also validate in the function: name not blank, email matches a basic email pattern.
- Delete any events whose title starts with "BUGTEST" (my test data).
Do not change the UI.

Result: "Refactor RSVP capacity check and writes" (version 2), one new migration
`20261129193934_secure_rsvp_writes_and_enforce_capacity.sql`. Verified with the same probe
(see capacity-probe-after.txt).
