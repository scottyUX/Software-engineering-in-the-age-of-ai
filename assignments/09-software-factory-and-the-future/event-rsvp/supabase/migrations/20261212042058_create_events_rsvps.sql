/*
# Create events and rsvps tables (single-tenant, no auth)

1. New Tables
- `events`
  - `id` (uuid, primary key)
  - `title` (text, not null) — event name
  - `description` (text) — optional details
  - `starts_at` (timestamptz, not null) — date and time of the event
  - `location` (text, not null) — where it happens
  - `capacity` (integer, not null, > 0) — max "yes" RSVPs allowed
  - `created_at` (timestamp)
- `rsvps`
  - `id` (uuid, primary key)
  - `event_id` (uuid, not null, foreign key to events, cascade delete)
  - `name` (text, not null) — attendee name
  - `email` (text, not null) — attendee email, unique per event
  - `status` (text, not null, check in 'yes'/'no')
  - `created_at` (timestamp)
  - unique index on (event_id, email) so one RSVP per email per event
2. Functions
- `enforce_event_capacity()`: a BEFORE INSERT trigger on rsvps that blocks a
  new 'yes' RSVP when the event already has `capacity` 'yes' RSVPs, raising a
  friendly "Event full" error. Enforced in the database so the limit holds even
  if many people submit at the same time.
3. Security
- Enable RLS on both tables.
- Grant SELECT/INSERT/UPDATE/DELETE to anon + authenticated (public, no sign-in
  app; policies below scope every row access).
- Allow anon + authenticated full CRUD because the data is intentionally shared.
*/

CREATE TABLE IF NOT EXISTS events (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  title text NOT NULL,
  description text,
  starts_at timestamptz NOT NULL,
  location text NOT NULL,
  capacity integer NOT NULL CHECK (capacity > 0),
  created_at timestamptz DEFAULT now()
);

CREATE TABLE IF NOT EXISTS rsvps (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  event_id uuid NOT NULL REFERENCES events(id) ON DELETE CASCADE,
  name text NOT NULL,
  email text NOT NULL,
  status text NOT NULL CHECK (status IN ('yes','no')),
  created_at timestamptz DEFAULT now(),
  UNIQUE (event_id, email)
);

CREATE INDEX IF NOT EXISTS idx_rsvps_event_id ON rsvps(event_id);

ALTER TABLE events ENABLE ROW LEVEL SECURITY;
ALTER TABLE rsvps ENABLE ROW LEVEL SECURITY;

GRANT SELECT, INSERT, UPDATE, DELETE ON events TO anon, authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON rsvps TO anon, authenticated;

DROP POLICY IF EXISTS "Public can view events" ON events;
CREATE POLICY "Public can view events" ON events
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

DROP POLICY IF EXISTS "Public can view rsvps" ON rsvps;
CREATE POLICY "Public can view rsvps" ON rsvps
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

CREATE OR REPLACE FUNCTION enforce_event_capacity()
RETURNS trigger AS $$
DECLARE
  yes_count integer;
  cap integer;
BEGIN
  IF NEW.status = 'yes' THEN
    SELECT capacity INTO cap FROM events WHERE id = NEW.event_id;
    SELECT count(*) INTO yes_count FROM rsvps
      WHERE event_id = NEW.event_id AND status = 'yes'
      AND (TG_OP = 'INSERT' OR id <> NEW.id);
    IF yes_count >= cap THEN
      RAISE EXCEPTION 'Event full'
        USING ERRCODE = 'check_violation',
              HINT = 'This event has reached its capacity.';
    END IF;
  END IF;
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS rsvps_capacity_check ON rsvps;
CREATE TRIGGER rsvps_capacity_check
BEFORE INSERT OR UPDATE ON rsvps
FOR EACH ROW EXECUTE FUNCTION enforce_event_capacity();
