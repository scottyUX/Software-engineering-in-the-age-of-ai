/*
# Create events and rsvps tables (single-tenant, no auth)

1. New Tables
- `events`: community events that visitors can RSVP to.
  - `id` (uuid, primary key, auto-generated)
  - `title` (text, not null) — event name
  - `description` (text, not null, default '') — what the event is about
  - `starts_at` (timestamptz, not null) — date and time of the event
  - `location` (text, not null) — where it takes place
  - `capacity` (integer, not null, positive) — max number of "yes" attendees
  - `created_at` (timestamp, auto)
- `rsvps`: individual attendee responses linked to an event.
  - `id` (uuid, primary key, auto-generated)
  - `event_id` (uuid, not null, foreign key to events, cascades on delete)
  - `attendee_name` (text, not null)
  - `attendee_email` (text, not null)
  - `status` (text, not null, 'yes' or 'no')
  - `created_at` (timestamp, auto)
2. Constraints
- `capacity` must be a positive integer (checked in the database).
- `status` must be exactly 'yes' or 'no'.
- An email can only have one RSVP per event; a newer RSVP replaces the older one
  so repeat visitors can change their mind.
3. Security
- Enable RLS on both tables.
- Grant full CRUD to `anon` + `authenticated` (this app intentionally has no
  sign-in; the data is shared and public).
- Allow anon + authenticated read/write because the data is intentionally
  public/shared for this single-tenant RSVP app.
4. Important Notes
- Capacity is enforced in the app (count of 'yes' RSVPs vs capacity) because a
  yes/no RSVP list can change; the database stores the raw responses.
- RSVP rows are removed automatically when their event is deleted.
*/

CREATE TABLE IF NOT EXISTS events (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  title text NOT NULL,
  description text NOT NULL DEFAULT '',
  starts_at timestamptz NOT NULL,
  location text NOT NULL,
  capacity integer NOT NULL CHECK (capacity > 0 AND capacity = floor(capacity)),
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

CREATE INDEX IF NOT EXISTS idx_rsvps_event_id ON rsvps(event_id);
CREATE INDEX IF NOT EXISTS idx_events_starts_at ON events(starts_at);

ALTER TABLE events ENABLE ROW LEVEL SECURITY;
ALTER TABLE rsvps ENABLE ROW LEVEL SECURITY;

GRANT SELECT, INSERT, UPDATE, DELETE ON events TO anon, authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON rsvps TO anon, authenticated;

DROP POLICY IF EXISTS "events_select" ON events;
CREATE POLICY "events_select" ON events FOR SELECT
TO anon, authenticated USING (true);

DROP POLICY IF EXISTS "events_insert" ON events;
CREATE POLICY "events_insert" ON events FOR INSERT
TO anon, authenticated WITH CHECK (true);

DROP POLICY IF EXISTS "events_update" ON events;
CREATE POLICY "events_update" ON events FOR UPDATE
TO anon, authenticated USING (true) WITH CHECK (true);

DROP POLICY IF EXISTS "events_delete" ON events;
CREATE POLICY "events_delete" ON events
TO anon, authenticated USING (true);

DROP POLICY IF EXISTS "rsvps_select" ON rsvps;
CREATE POLICY "rsvps_select" ON rsvps FOR SELECT
TO anon, authenticated USING (true);

DROP POLICY IF EXISTS "rsvps_insert" ON rsvps;
CREATE POLICY "rsvps_insert" ON rsvps FOR INSERT
TO anon, authenticated WITH CHECK (true);

DROP POLICY IF EXISTS "rsvps_update" ON rsvps;
CREATE POLICY "rsvps_update" ON rsvps FOR UPDATE
TO anon, authenticated USING (true) WITH CHECK (true);

DROP POLICY IF EXISTS "rsvps_delete" ON rsvps;
CREATE POLICY "rsvps_delete" ON rsvps
TO anon, authenticated USING (true);
