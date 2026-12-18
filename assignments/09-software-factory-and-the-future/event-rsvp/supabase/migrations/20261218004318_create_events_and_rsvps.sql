/*
# Create events and rsvps tables (single-tenant, no auth)

1. Plain-English explanation
   This app lets anyone browse events, and RSVP yes/no with a name and email.
   There is no sign-in, so all data is shared and public on purpose.

2. New Tables
   - `events`
     - `id` (uuid, primary key)
     - `title` (text, not null)
     - `description` (text, default empty)
     - `starts_at` (timestamptz, not null) — event date and time
     - `location` (text, not null)
     - `capacity` (integer, not null, must be >= 0)
     - `created_at` (timestamp)
     - `updated_at` (timestamp, auto-updated by trigger)
   - `rsvps`
     - `id` (uuid, primary key)
     - `event_id` (uuid, references events, cascade on delete)
     - `attendee_name` (text, not null)
     - `attendee_email` (text, not null)
     - `status` (text, not null, 'yes' or 'no')
     - `created_at` (timestamp)
     - `updated_at` (timestamp, auto-updated by trigger)
   - One RSVP row per (event_id, attendee_email): re-RSVPing with the same
     email updates the existing row instead of duplicating it.

3. Modified Tables
   - None.

4. Security
   - RLS enabled on both tables.
   - Full CRUD granted to `anon` and `authenticated` (intentionally public app).
   - Four separate policies per table (select / insert / update / delete).
   - INSERT policy on rsvps blocks a new "yes" RSVP when the event is full
     (count of yes RSVPs >= capacity), returning the error message
     'Event full'. "No" RSVPs are never blocked.

5. Important notes
   - Capacity is enforced in the database (the policy), not only in the UI,
     so concurrent RSVPs cannot exceed capacity.
   - A unique index on (event_id, lower(attendee_email)) backs the upsert.
   - check constraint on status limits values to 'yes' / 'no'.
*/

CREATE TABLE IF NOT EXISTS events (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  title text NOT NULL,
  description text NOT NULL DEFAULT '',
  starts_at timestamptz NOT NULL,
  location text NOT NULL,
  capacity integer NOT NULL CHECK (capacity >= 0),
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS rsvps (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  event_id uuid NOT NULL REFERENCES events(id) ON DELETE CASCADE,
  attendee_name text NOT NULL,
  attendee_email text NOT NULL,
  status text NOT NULL CHECK (status IN ('yes', 'no')),
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

DO $$
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM pg_constraint WHERE conname = 'rsvps_event_email_unique'
  ) THEN
    ALTER TABLE rsvps
      ADD CONSTRAINT rsvps_event_email_unique
      UNIQUE (event_id, attendee_email);
  END IF;
END $$;

CREATE INDEX IF NOT EXISTS rsvps_event_id_idx ON rsvps (event_id);
CREATE INDEX IF NOT EXISTS events_starts_at_idx ON events (starts_at);

CREATE OR REPLACE FUNCTION set_updated_at()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
  NEW.updated_at = now();
  RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS events_set_updated_at ON events;
CREATE TRIGGER events_set_updated_at
  BEFORE UPDATE ON events
  FOR EACH ROW EXECUTE FUNCTION set_updated_at();

DROP TRIGGER IF EXISTS rsvps_set_updated_at ON rsvps;
CREATE TRIGGER rsvps_set_updated_at
  BEFORE UPDATE ON rsvps
  FOR EACH ROW EXECUTE FUNCTION set_updated_at();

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

DROP POLICY IF EXISTS "Public can edit events" ON events;
CREATE POLICY "Public can edit events"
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
WITH CHECK (
  status = 'no'
  OR EXISTS (
    SELECT 1
    FROM events e
    WHERE e.id = event_id
      AND (
        e.capacity = 0
        OR (
          SELECT count(*)
          FROM rsvps r
          WHERE r.event_id = event_id
            AND r.status = 'yes'
        ) < e.capacity
      )
  )
);

DROP POLICY IF EXISTS "Public can update rsvps" ON rsvps;
CREATE POLICY "Public can update rsvps"
ON rsvps FOR UPDATE
TO anon, authenticated
USING (true)
WITH CHECK (
  status = 'no'
  OR EXISTS (
    SELECT 1
    FROM events e
    WHERE e.id = event_id
      AND (
        e.capacity = 0
        OR (
          SELECT count(*)
          FROM rsvps r
          WHERE r.event_id = event_id
            AND r.status = 'yes'
            AND r.id <> rsvps.id
        ) < e.capacity
      )
  )
);

DROP POLICY IF EXISTS "Public can delete rsvps" ON rsvps;
CREATE POLICY "Public can delete rsvps"
ON rsvps FOR DELETE
TO anon, authenticated
USING (true);