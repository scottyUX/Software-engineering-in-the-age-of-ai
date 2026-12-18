# RSVPly — Event RSVP app

Generated with [bolt.new](https://bolt.new/) (Week 9), then reviewed and fixed by hand.
See [`writeup.md`](writeup.md) for the prompts, the issues found and the fixes.

Create, edit and delete events (title, description, date/time, location, capacity).
Visitors RSVP yes/no with name and email. Yes RSVPs stop at capacity ("Event full");
each event shows a live "yes vs. capacity" count. Capacity `0` means unlimited.

**Stack:** React 18 + TypeScript + Vite + Tailwind CSS. Data lives in Supabase
(Postgres) and the browser talks to it with `@supabase/supabase-js`. There is no
separate backend: rules (capacity, email normalization) are enforced in the database
by the migrations in `supabase/migrations/`.

## Prerequisites
- Node.js 18+ (tested with Node 24) and npm
- A Supabase project: the one Bolt created, or a free one at <https://supabase.com>
- Optional, for the database tests: PostgreSQL 14+ with `psql` (tested with 18)

## Environment
Create `.env` in this folder (it is git-ignored, never commit it):

```bash
VITE_SUPABASE_URL=https://<project-ref>.supabase.co
VITE_SUPABASE_ANON_KEY=<anon public key>
```

Both values are under **Project Settings → API** in Supabase (in Bolt: **Database**
tab → project settings). The anon key is a public client key, but keep it out of git.

## Database setup (own Supabase project only)
Bolt has already applied both migrations to its database. For a new Supabase project,
run these two files **in order** in the Supabase SQL editor (or `supabase db push`):

1. `supabase/migrations/20261218004318_create_events_and_rsvps.sql` (Bolt's tables)
2. `supabase/migrations/20261218020000_fix_capacity_enforcement.sql` (the fix)

## Install and run
```bash
npm install
npm run dev          # http://localhost:5173
```

Other scripts:

| Command | What it does |
|---|---|
| `npm run build` | production build into `dist/` |
| `npm run preview` | serve the production build |
| `npm run lint` | ESLint |
| `npm run typecheck` | TypeScript check |
| `./supabase/tests/run_capacity_tests.sh` | 7 capacity tests on a throwaway local Postgres database |
| `./supabase/tests/run_capacity_tests.sh original` | the same tests against Bolt's original migration only (6 of them fail) |

## Project layout
```
src/App.tsx                  views: list / detail / create / edit
src/components/              EventCard, EventDetail, EventForm, RsvpForm
src/lib/api.ts               Supabase queries + friendly error messages
supabase/migrations/         schema, RLS policies, capacity triggers
supabase/tests/              capacity test script (local Postgres)
docs/                        screenshots after the fix
```

## Known limitations
There is no sign-in, as in the generated app: anyone can edit or delete any event, and the
attendee list shows every email address publicly. That is acceptable for a classroom
demo but not for real use (see the writeup).
