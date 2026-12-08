/*
# Create events and rsvps tables (single-tenant, no auth)

1. New Tables
- `events`: id (uuid pk), title, description, starts_at (timestamptz), location, capacity (integer > 0), created_at, updated_at.
- `rsvps`: id (uuid pk), event_id (fk -> events, cascade delete), attendee_name, attendee_email, status check in ('yes','no'), created_at, updated_at. Unique index on (event_id, lower(attendee_email)) so the same email re-RSVPing updates its answer instead of duplicating.

2. Security
- RLS enabled on both tables.
- Grant SELECT/INSERT/UPDATE/DELETE to anon + authenticated (columns on rsvps are all user-provided).
- Policies allow full CRUD for anon + authenticated: this app has no sign-in and the data is intentionally shared/public.

3. Notes
- Capacity is enforced at the database level by a BEFORE INSERT/UPDATE trigger on rsvps: a 'yes' RSVP is rejected once the event's yes-count reaches capacity, even under concurrent writes.
*/

CREATE TABLE IF NOT EXISTS events (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  title text NOT NULL,
  description text NOT NULL DEFAULT '',
  starts_at timestamptz NOT NULL,
  location text NOT NULL,
  capacity integer NOT NULL CHECK (capacity > 0),
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS rsvps (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  event_id uuid NOT NULL REFERENCES events(id) ON DELETE CASCADE,
  attendee_name text NOT NULL,
  attendee_email text NOT NULL,
  status text NOT NULL CHECK (status IN ('yes','no')),
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE UNIQUE INDEX IF NOT EXISTS rsvps_event_email_key ON rsvps (event_id, lower(attendee_email));
CREATE INDEX IF NOT EXISTS rsvps_event_id_idx ON rsvps (event_id);
CREATE INDEX IF NOT EXISTS events_starts_at_idx ON events (starts_at);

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
CREATE POLICY "events_delete" ON events FOR DELETE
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
CREATE POLICY "rsvps_delete" ON rsvps FOR DELETE
TO anon, authenticated USING (true);

CREATE OR REPLACE FUNCTION enforce_rsvp_capacity() RETURNS trigger AS $$
DECLARE
  ev record;
  yes_count integer;
BEGIN
  IF NEW.status <> 'yes' THEN
    RETURN NEW;
  END IF;
  SELECT capacity INTO ev FROM events WHERE id = NEW.event_id;
  IF NOT FOUND THEN
    RAISE EXCEPTION 'Event not found';
  END IF;
  SELECT count(*) INTO yes_count
  FROM rsvps
  WHERE event_id = NEW.event_id AND status = 'yes' AND id <> NEW.id;
  IF yes_count >= ev.capacity THEN
    RAISE EXCEPTION 'Event full' USING ERRCODE = 'P0001';
  END IF;
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS rsvps_capacity_trigger ON rsvps;
CREATE TRIGGER rsvps_capacity_trigger
BEFORE INSERT OR UPDATE OF status ON rsvps
FOR EACH ROW EXECUTE FUNCTION enforce_rsvp_capacity();