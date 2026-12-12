# Week 9 — The Software Factory: Writeup

## 1. Prompt(s) & Iterations

- **Platform:** [bolt.new](https://bolt.new/)
- **Iterations:** **1 iteration** (Version 1 generated the full **RSVPly** React + TypeScript + Tailwind + Supabase app, passed Bolt's build and typecheck, and rendered `/events-list`).
- **Final Prompt Used** (from `starter/PROMPT.md`):
  > Build a small **Event RSVP** web app.
  >
  > **Entities**
  > - `Event`: title, description, date/time, location, capacity (integer).
  > - `RSVP`: attendee name, email, status (`yes` / `no`), linked to an event.
  >
  > **Features**
  > - Create, view, edit, and delete events (CRUD).
  > - On an event page, a visitor can RSVP `yes` or `no` with their name and email.
  > - Enforce capacity: block new `yes` RSVPs once the event is full; show "Event full".
  > - Show a live count of `yes` RSVPs vs. capacity on each event.
  > - Basic validation (required fields, valid email) and friendly error messages.
  >
  > **Tech**
  > - Any modern full-stack default the generator prefers.
  > - Persistent storage (a database or file store).
  > - A clean, simple UI that surfaces: list of events, event detail + RSVP form, and a "create event" form.
  >
  > **Deliverable**
  > - A running app with clear instructions to run it locally.

---

## 2. Issues Found & Fixed

All four issues below were discovered during local setup and code review of the exported `event-rsvp/` project and fixed **by hand (assisted by Antigravity)** rather than re-prompting Bolt:

### Issue 1 — Fractional Capacity Bypasses Client Validation (`src/components/EventForm.tsx`)
- **What Bolt got wrong:** `EventForm.tsx` validated capacity with `if (!values.capacity || values.capacity < 1)`, which allowed non-integer floats (e.g., `2.5`) to pass client validation and then fail at PostgreSQL's `capacity integer NOT NULL` column with an opaque `"We could not save the event"` error.
- **How we fixed it:** Updated validation to check `!Number.isInteger(values.capacity) || values.capacity < 1` with the clear message `"Capacity must be a whole number of at least 1."`, and handled empty numeric inputs cleanly.

### Issue 2 — Editing an Event Allows Lowering Capacity Below Existing `yes` RSVPs (`src/components/EventForm.tsx`, `src/pages/EventDetail.tsx`)
- **What Bolt got wrong:** When editing an existing event, an organizer could reduce `capacity` below the number of attendees who had already RSVPed `yes` (e.g., 5 confirmed `yes` RSVPs and changing capacity to `2`), leaving the event in an inconsistent over-capacity state.
- **How we fixed it:** Added a `minCapacity` prop to `EventForm` (set to `Math.max(1, yesCount)` in `EventDetail.tsx`), enforced `values.capacity >= minCapacity` in validation, and set the HTML `min` attribute accordingly.

### Issue 3 — Public Attendee List Leaks Raw Email Addresses (`src/pages/EventDetail.tsx`)
- **What Bolt got wrong:** The unauthenticated event detail page rendered every attendee's full email address (`· {r.email}`) in the public "Who's coming" list, exposing attendee PII to any visitor.
- **How we fixed it:** Removed `r.email` from the rendered attendee list item in `EventDetail.tsx` so only the attendee's name and `Going` / `Not going` badge are shown publicly, while keeping email-based upsert deduplication intact.

### Issue 4 — Missing `.env` Crashes the App with a Blank Screen (`src/lib/supabase.ts`, `src/App.tsx`, `.env.example`)
- **What Bolt got wrong:** Because `.env` is gitignored, running `npm run dev` on a fresh clone called `createClient(undefined, undefined)` at module load time, throwing an uncaught error and rendering a blank white screen.
- **How we fixed it:** Added an `isSupabaseConfigured` guard in `src/lib/supabase.ts`, rendered a clear configuration banner in `src/App.tsx` when `VITE_SUPABASE_URL` or `VITE_SUPABASE_ANON_KEY` are missing, added `.env.example`, and expanded `event-rsvp/README.md` with explicit prerequisites, env, database migration, and run steps.

---

## 3. What I Learned
Generating an app with `bolt.new` compressed hours of React, Tailwind, and Supabase schema/trigger scaffolding into a single prompt, letting me focus immediately on reviewing behavior rather than writing boilerplate. However, the generator optimized for the happy path in Bolt's hosted preview and left subtle edge cases—like fractional capacity validation, lowering capacity below existing RSVPs, public PII exposure of emails, and an unguarded crash when `.env` is absent locally. If this app had to *improve itself* autonomously with minimal human input, **schema/migration drift and silent regressions in business rules** (such as capacity enforcement or RLS policies) would break first as the agent edited UI and database logic without end-to-end checks. To prevent that, I would add a **mandatory automated verification guardrail**: an ephemeral test suite (unit + integration tests against a local/test database) plus `tsc --noEmit` and `eslint` that must pass before any self-generated change can be merged.
