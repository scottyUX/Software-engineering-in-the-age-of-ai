# Event RSVP

Event RSVP app generated with [bolt.new](https://bolt.new/) and then hardened by hand (see `../writeup.md`).
React + Vite + Tailwind on the frontend, Supabase (Postgres) for storage.

## Prerequisites
- Node.js 18+ and npm
- A Supabase project (the free tier is enough)

## Environment
Copy `.env.example` to `.env` and fill in your values (Supabase → Project Settings → API):

| Variable | What |
|---|---|
| `VITE_SUPABASE_URL` | Project URL |
| `VITE_SUPABASE_ANON_KEY` | Public anon key (it ends up in the browser bundle, so it is not a secret; access is controlled by grants/RLS) |

`.env` is git-ignored and must never be committed.

## Database setup
Run the SQL files in `supabase/migrations/` **in filename order** in the Supabase SQL editor
(or `supabase db push` if you use the Supabase CLI):
1. `..._create_events_and_rsvps.sql`: tables and policies
2. `..._add_submit_rsvp_function.sql`: the `submit_rsvp` RPC (capacity + validation)
3. `..._lock_down_rsvps.sql`: **hand fix**: blocks direct RSVP writes, hides emails, locks the event row during the capacity check

## Install & run
```bash
npm install
npm run dev        # http://localhost:5173
```

Other scripts: `npm run build` (production build to `dist/`), `npm run preview`, `npm run lint`, `npm run typecheck`.
