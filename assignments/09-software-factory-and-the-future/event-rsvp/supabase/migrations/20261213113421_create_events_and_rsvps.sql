/*
# Create events and rsvps tables (single-tenant, no auth)

1. New Tables
- `events`
  - `id` (uuid, primary key, default random)
  - `title` (text, not null) — event name
  - `description` (text, nullable) — what the event is about
  - `starts_at` (timestamptz, not null) — event date and time
  - `location` (text, not null) — where it happens
  - `capacity` (integer, not null, > 0) — max number of "yes" RSVPs
  - `created_at` (timestamp)
- `rsvps`
  - `id` (uuid, primary key, default random)
  - `event_id` (uuid, not null, foreign key to events, deletes cascade with the event)
  - `attendee_name` (text, not null)
  - `email` (text, not null)
  - `status` (text, not null, 'yes' or 'no')
  - `created_at` (timestamp)
  - Unique on (event_id, email): the same email updates its RSVP instead of duplicating.

2. Security
- Enable RLS on both tables.
- Grant SELECT/INSERT/UPDATE/DELETE to `anon` + `authenticated` because the app has no sign-in and data is intentionally public.
- Allow anon + authenticated full CRUD via per-verb policies (no FOR ALL).

3. Notes
- One RSVP row per (event, email). A repeat submission with the same email is treated as an update, enforced with a unique index.
- Capacity is enforced in the frontend flow by counting yes RSVPs before inserting; the count query and index `rsvps_event_id_status_idx` keep that fast.
*/

CREATE TABLE IF NOT EXISTS events (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  title text NOT NULL,
  description text,
  starts_at timestamptz NOT NULL,
  location text NOT NULL,
  capacity integer NOT NULL CHECK (capacity > 0),
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS rsvps (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  event_id uuid NOT NULL REFERENCES events(id) ON DELETE CASCADE,
  attendee_name text NOT NULL,
  email text NOT NULL,
  status text NOT NULL CHECK (status IN ('yes', 'no')),
  created_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (event_id, email)
);

CREATE INDEX IF NOT EXISTS rsvps_event_id_status_idx ON rsvps (event_id, status);
CREATE INDEX IF NOT EXISTS events_starts_at_idx ON events (starts_at);

ALTER TABLE events ENABLE ROW LEVEL SECURITY;
ALTER TABLE rsvps ENABLE ROW LEVEL SECURITY;

GRANT SELECT, INSERT, UPDATE, DELETE ON events TO anon, authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON rsvps TO anon, authenticated;

DROP POLICY IF EXISTS "Public can read events" ON events;
CREATE POLICY "Public can read events" ON events
FOR SELECT TO anon, authenticated USING (true);

DROP POLICY IF EXISTS "Public can create events" ON events;
CREATE POLICY "Public can create events" ON events
FOR INSERT TO anon, authenticated WITH CHECK (true);

DROP POLICY IF EXISTS "Public can update events" ON events;
CREATE POLICY "Public can update events" ON events
FOR UPDATE TO anon, authenticated USING (true) WITH CHECK (true);

DROP POLICY IF EXISTS "Public can delete events" ON events;
CREATE POLICY "Public can delete events" ON events
FOR DELETE TO anon, authenticated USING (true);

DROP POLICY IF EXISTS "Public can read rsvps" ON rsvps;
CREATE POLICY "Public can read rsvps" ON rsvps
FOR SELECT TO anon, authenticated USING (true);

DROP POLICY IF EXISTS "Public can create rsvps" ON rsvps;
CREATE POLICY "Public can create rsvps" ON rsvps
FOR INSERT TO anon, authenticated WITH CHECK (true);

DROP POLICY IF EXISTS "Public can update rsvps" ON rsvps;
CREATE POLICY "Public can update rsvps" ON rsvps
FOR UPDATE TO anon, authenticated USING (true) WITH CHECK (true);

DROP POLICY IF EXISTS "Public can delete rsvps" ON rsvps;
CREATE POLICY "Public can delete rsvps" ON rsvps
FOR DELETE TO anon, authenticated USING (true);
