/*
# Create events and rsvps tables (single-tenant, no auth)

1. New Tables
- `events`
  - `id` (uuid, primary key)
  - `title` (text, not null) — event name
  - `description` (text) — optional details about the event
  - `location` (text, not null) — where the event takes place
  - `starts_at` (timestamptz, not null) — when the event starts
  - `capacity` (integer, not null) — max attendees, 0 = unlimited
  - `created_at` (timestamp)
- `rsvps`
  - `id` (uuid, primary key)
  - `event_id` (uuid, not null, foreign key to `events` with cascade delete)
  - `name` (text, not null) — attendee's full name
  - `email` (text, not null) — attendee's email, unique per event
  - `status` (text, not null, default 'yes') — one of 'yes', 'no', 'maybe'
  - `created_at` (timestamp)

2. Security
- Enable RLS on both tables.
- Grant SELECT/INSERT/UPDATE/DELETE on `events` and SELECT/INSERT/UPDATE/DELETE on `rsvps`
  to `anon` + `authenticated` so the Data API can reach them.
- Allow anon + authenticated CRUD because the app has no sign-in; the data is
  intentionally public/shared (a shared event RSVP page).
- Unique constraint on (`event_id`, `email`) so the same email cannot RSVP twice
  to one event; updating an existing row lets a guest change their reply.

3. Notes
- No `user_id` columns: single-tenant app without authentication.
- Cascade delete on `rsvps.event_id` so removing an event removes its replies.
*/

CREATE TABLE IF NOT EXISTS events (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  title text NOT NULL,
  description text,
  location text NOT NULL,
  starts_at timestamptz NOT NULL,
  capacity integer NOT NULL DEFAULT 0 CHECK (capacity >= 0),
  created_at timestamptz DEFAULT now()
);

CREATE TABLE IF NOT EXISTS rsvps (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  event_id uuid NOT NULL REFERENCES events(id) ON DELETE CASCADE,
  name text NOT NULL,
  email text NOT NULL,
  status text NOT NULL DEFAULT 'yes' CHECK (status IN ('yes', 'no', 'maybe')),
  created_at timestamptz DEFAULT now(),
  UNIQUE (event_id, email)
);

CREATE INDEX IF NOT EXISTS rsvps_event_id_idx ON rsvps (event_id);

ALTER TABLE events ENABLE ROW LEVEL SECURITY;
ALTER TABLE rsvps ENABLE ROW LEVEL SECURITY;

GRANT SELECT, INSERT, UPDATE, DELETE ON events TO anon, authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON rsvps TO anon, authenticated;

DROP POLICY IF EXISTS "public_select_events" ON events;
CREATE POLICY "public_select_events" ON events FOR SELECT
TO anon, authenticated USING (true);

DROP POLICY IF EXISTS "public_insert_events" ON events;
CREATE POLICY "public_insert_events" ON events FOR INSERT
TO anon, authenticated WITH CHECK (true);

DROP POLICY IF EXISTS "public_update_events" ON events;
CREATE POLICY "public_update_events" ON events FOR UPDATE
TO anon, authenticated USING (true) WITH CHECK (true);

DROP POLICY IF EXISTS "public_delete_events" ON events;
CREATE POLICY "public_delete_events" ON events FOR DELETE
TO anon, authenticated USING (true);

DROP POLICY IF EXISTS "public_select_rsvps" ON rsvps;
CREATE POLICY "public_select_rsvps" ON rsvps FOR SELECT
TO anon, authenticated USING (true);

DROP POLICY IF EXISTS "public_insert_rsvps" ON rsvps;
CREATE POLICY "public_insert_rsvps" ON rsvps FOR INSERT
TO anon, authenticated WITH CHECK (true);

DROP POLICY IF EXISTS "public_update_rsvps" ON rsvps;
CREATE POLICY "public_update_rsvps" ON rsvps FOR UPDATE
TO anon, authenticated USING (true) WITH CHECK (true);

DROP POLICY IF EXISTS "public_delete_rsvps" ON rsvps;
CREATE POLICY "public_delete_rsvps" ON rsvps FOR DELETE
TO anon, authenticated USING (true);