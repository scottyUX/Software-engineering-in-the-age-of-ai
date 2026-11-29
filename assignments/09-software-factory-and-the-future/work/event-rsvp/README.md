# Event RSVP

A small web app for creating events and collecting yes/no RSVPs with an enforced
capacity. Generated with [bolt.new](https://bolt.new/) from the course's
`starter/PROMPT.md`, then evaluated and fixed (see [`../writeup.md`](../writeup.md)).

**Stack:** React 18 + TypeScript + Vite + Tailwind CSS, with Supabase (Postgres) as the
database ("Bolt Database"). Capacity is enforced inside the database by the
`submit_rsvp` function.

## Prerequisites

- **Node.js 18 or newer** (tested with Node 22) and npm
- A **Supabase project** with the migrations in `supabase/migrations/` applied.
  The project Bolt created already has them. To use your own project, run the five
  SQL files in order in the Supabase SQL editor, or `supabase db push` with the
  Supabase CLI.

## Install

```bash
cd event-rsvp
npm install
```

## Environment

Copy the example file and fill in your Supabase URL and anon key
(Supabase dashboard → Project Settings → API):

```bash
cp .env.example .env        # Windows PowerShell: Copy-Item .env.example .env
```

| Variable | Meaning |
|---|---|
| `VITE_SUPABASE_URL` | Supabase project URL, e.g. `https://abcd.supabase.co` |
| `VITE_SUPABASE_ANON_KEY` | Supabase anon (public) API key |

`.env` is git-ignored. Without these values the app stops at startup with
"Missing Supabase configuration".

## Run

```bash
npm run dev        # http://localhost:5173
```

Other scripts:

| Command | What it does |
|---|---|
| `npm test` | Unit tests (vitest), run in `TZ=Europe/Istanbul` to catch time-zone bugs |
| `npm run typecheck` | TypeScript check |
| `npm run lint` | ESLint |
| `npm run build` / `npm run preview` | Production build and local preview |

## Features

- Create, view, edit and delete events (title, description, date/time, location, capacity).
- Event page with "X of N going" and a progress bar; counts update live (Supabase Realtime).
- RSVP yes/no with name and email. One RSVP per email per event; answering again changes it.
- "Event full": once yes-RSVPs reach capacity, new yes answers are rejected by the
  database (also when switching from no to yes, and under concurrent requests).
- Validation with friendly messages: required fields, valid email, whole-number
  capacity ≥ 1, no new events in the past, capacity not below the people already going.

## Project layout

```
src/App.tsx                 views: list, detail, create, edit
src/components/Events.tsx   EventForm, EventCard, EventDetail, RsvpList
src/components/RsvpForm.tsx RSVP form
src/lib/api.ts              Supabase calls
src/lib/validation.ts       form validation + local-time helper (+ .test.ts)
supabase/migrations/        tables, RLS policies, submit_rsvp function
```

## Known limitations

- No sign-in: anyone can create, edit or delete events (as the spec asked).
- The `rsvps` table is still readable through the Supabase API, so emails are not
  shown in the UI but are not fully private. See the writeup.
