# RSVPly — Event RSVP App

A React + TypeScript + Vite event RSVP application backed by Supabase (PostgreSQL + RLS + capacity-enforcement trigger).

## Prerequisites

- **Node.js** >= 20 and **npm** >= 10
- A **Supabase** project (free tier works) with the schema in `supabase/migrations/20261212042058_create_events_rsvps.sql` applied.

## Install

```bash
cd event-rsvp
npm install
```

## Environment & Database Setup

1. Copy `.env.example` to `.env`:
   ```bash
   cp .env.example .env
   ```
2. Set your Supabase credentials in `.env`:
   ```env
   VITE_SUPABASE_URL=https://<your-project-ref>.supabase.co
   VITE_SUPABASE_ANON_KEY=<your-anon-key>
   ```
3. Run the SQL migration in `supabase/migrations/20261212042058_create_events_rsvps.sql` in your Supabase SQL Editor (creates `events`, `rsvps`, RLS policies, and the `enforce_event_capacity()` trigger).

## Run Locally

```bash
npm run dev
```

Open the printed `http://localhost:5173` URL in your browser.

### Other Useful Scripts

- `npm run typecheck` — TypeScript type check (`tsc --noEmit`)
- `npm run lint` — ESLint check
- `npm run build` — Production Vite bundle (`dist/`)

## Features

- Create, view, edit, and delete events (title, description, date/time, location, integer capacity).
- Event detail page with a `yes` / `no` RSVP form (name + email; one RSVP per email per event).
- Database-enforced capacity limit via `enforce_event_capacity()` trigger ("Event full" when at capacity) plus edit-time protection against lowering capacity below existing `yes` RSVPs.
- Live count of `yes` RSVPs vs. capacity on event cards and detail pages.
- Client-side validation for required fields, valid email format, and whole-number capacity.
