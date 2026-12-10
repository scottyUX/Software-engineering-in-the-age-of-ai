# Event RSVP

A small event RSVP app built with bolt.new. It has:

- a list of events, plus create, edit and delete
- an RSVP form on each event (yes / no, name + email)
- a live count of yes replies against capacity
- an "Event full" message once capacity is reached

The capacity rule and the RSVP rules are enforced inside the database, so they hold even
if someone bypasses the form.

## Prerequisites

| Tool | Version | Why |
|---|---|---|
| Node.js | 18 or newer (20 LTS recommended) | Vite dev server and build |
| npm | comes with Node | installs dependencies |
| A Supabase project | free tier is enough | database (Postgres) and API |
| Supabase CLI *(optional)* | any recent version | applies the migrations from the terminal |
| Python 3.10+ *(only for the DB tests)* | | `tests/test_capacity_trigger.py` |

## Install

```bash
npm install
```

## Environment

Create a `.env` file in this folder. It is git-ignored, so never commit it. You can
start from the example:

```bash
cp .env.example .env
```

| Variable | Where to find it |
|---|---|
| `VITE_SUPABASE_URL` | Supabase dashboard → Project Settings → API → Project URL |
| `VITE_SUPABASE_ANON_KEY` | Supabase dashboard → Project Settings → API → `anon` public key |

The anon key is meant for browsers. What actually protects the data is the database: the
RSVP table can only be written through the `rsvp_submit` function, and attendee emails and
edit tokens can't be read through the API.

## Database setup

Apply the five migrations in `supabase/migrations/` **in filename order**. They are:

1. `20261210004355_create_events_and_rsvps.sql`: the tables, row-level security and grants
2. `20261210004410_seed_sample_events.sql`: three sample events
3. `20261210004554_enforce_rsvp_capacity.sql`: yes/no only, and the capacity trigger
4. `20261210005146_rsvp_edit_tokens.sql`: the `rsvp_submit` function, secret edit tokens,
   and hiding emails
5. `20261210010500_fix_capacity_trigger.sql`: a hand-written fix for two capacity bugs
   (see `../writeup.md`)

There are two ways to apply them:

- **Supabase CLI:**
  ```bash
  supabase link --project-ref <your-ref>
  supabase db push
  ```
- **Dashboard:** open the SQL Editor, then paste and run each file in order.

## Run

```bash
npm run dev        # http://localhost:5173
npm run build      # production build into dist/
npm run typecheck  # TypeScript check
```

## Test the database rules

These tests start a real, throwaway PostgreSQL 16 using
[pgserver](https://pypi.org/project/pgserver/), apply every migration, and check the
capacity rules. You don't need Docker or a Supabase account for them.

```bash
pip install pgserver psycopg2-binary pytest
pytest tests/test_capacity_trigger.py                      # 3 passed
RSVP_SKIP_FIX=1 pytest tests/test_capacity_trigger.py      # Bolt's original trigger: 2 failed
```

## Tech

- Vite + React + TypeScript, Tailwind CSS, lucide-react
- Supabase (Postgres) with:
  - row-level security
  - a `BEFORE INSERT OR UPDATE` capacity trigger that locks the event row while it checks
  - a `SECURITY DEFINER` RPC (`rsvp_submit`) as the only way to write RSVPs
