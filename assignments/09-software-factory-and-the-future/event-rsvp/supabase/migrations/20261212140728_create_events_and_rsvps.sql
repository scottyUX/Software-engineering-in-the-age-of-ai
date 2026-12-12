/*
# Create events and rsvps tables (single-tenant, no auth)

1. New Tables
- `events`
  - `id` (uuid, primary key, default generated)
  - `title` (text, not null) - event name
  - `description` (text, not null, default '') - optional event description
  - `starts_at` (timestamptz, not null) - event date and time
  - `location` (text, not null) - event location
  - `capacity` (integer, not null, positive) - maximum number of "yes" RSVPs
  - `created_at` (timestamptz, default now())
- `rsvps`
  - `id` (uuid, primary key, default generated)
  - `event_id` (uuid, not null, foreign key to events, cascades on delete)
  - `attendee_name` (text, not null)
  - `attendee_email` (text, not null)
  - `status` (text, not null, 'yes' or 'no')
  - `created_at` (timestamptz, default now())
  - Unique constraint on (event_id, attendee_email) so one person has one RSVP per event.

2. Security
- Enable RLS on both tables.
- Grant SELECT, INSERT, UPDATE, DELETE to `anon` and `authenticated`: this app has no
  sign-in screen, so all data is intentionally shared/public and managed through the app.
- Four separate policies per table (select/insert/update/delete), all `TO anon, authenticated`,
  using `USING (true)` / `WITH CHECK (true)` because the whole table is intentionally public.

3. Notes
- Capacity enforcement for new "yes" RSVPs is done in the frontend (live yes-count vs capacity)
  plus a database CHECK constraint on rsvps.status values. The check constraint on events.capacity
  (> 0) prevents nonsensical capacities.
- Index on rsvps.event_id for fast per-event RSVP lookups.
*/

CREATE TABLE IF NOT EXISTS events (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  title text NOT NULL,
  description text NOT NULL DEFAULT '',
  starts_at timestamptz NOT NULL,
  location text NOT NULL,
  capacity integer NOT NULL CHECK (capacity > 0),
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS rsvps (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  event_id uuid NOT NULL REFERENCES events(id) ON DELETE CASCADE,
  attendee_name text NOT NULL,
  attendee_email text NOT NULL,
  status text NOT NULL CHECK (status IN ('yes', 'no')),
  created_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (event_id, attendee_email)
);

CREATE INDEX IF NOT EXISTS rsvps_event_id_idx ON rsvps (event_id);

ALTER TABLE events ENABLE ROW LEVEL SECURITY;
ALTER TABLE rsvps ENABLE ROW LEVEL SECURITY;

GRANT SELECT, INSERT, UPDATE, DELETE ON events TO anon, authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON rsvps TO anon, authenticated;

DROP POLICY IF EXISTS "Public can view events" ON events;
CREATE POLICY "Public can view events"
ON events FOR SELECT
TO anon, authenticated
USING (true);

DROP POLICY IF EXISTS "Public can create events" ON events;
CREATE POLICY "Public can create events"
ON events FOR INSERT
TO anon, authenticated
WITH CHECK (true);

DROP POLICY IF EXISTS "Public can update events" ON events;
CREATE POLICY "Public can update events"
ON events FOR UPDATE
TO anon, authenticated
USING (true)
WITH CHECK (true);

DROP POLICY IF EXISTS "Public can delete events" ON events;
CREATE POLICY "Public can delete events"
ON events FOR DELETE
TO anon, authenticated
USING (true);

DROP POLICY IF EXISTS "Public can view rsvps" ON rsvps;
CREATE POLICY "Public can view rsvps"
ON rsvps FOR SELECT
TO anon, authenticated
USING (true);

DROP POLICY IF EXISTS "Public can create rsvps" ON rsvps;
CREATE POLICY "Public can create rsvps"
ON rsvps FOR INSERT
TO anon, authenticated
WITH CHECK (true);

DROP POLICY IF EXISTS "Public can update rsvps" ON rsvps;
CREATE POLICY "Public can update rsvps"
ON rsvps FOR UPDATE
TO anon, authenticated
USING (true)
WITH CHECK (true);

DROP POLICY IF EXISTS "Public can delete rsvps" ON rsvps;
CREATE POLICY "Public can delete rsvps"
ON rsvps FOR DELETE
TO anon, authenticated
USING (true);
