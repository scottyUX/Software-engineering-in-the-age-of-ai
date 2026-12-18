/*
# Fix RSVP capacity enforcement (hand-written fix of the Bolt-generated migration)

Problems in 20261218004318_create_events_and_rsvps.sql:

1. Wrong count. Inside `SELECT count(*) FROM rsvps r WHERE r.event_id = event_id`,
   the bare `event_id` resolves to `r.event_id` (the nearest table in scope), so the
   condition is always true and the policy counts "yes" RSVPs across ALL events. An
   empty event is reported full as soon as the whole table holds `capacity` yes RSVPs.
2. No "Event full" message. A failed RLS check can only raise the generic
   "new row violates row-level security policy", so the UI's "Event full" mapping
   never matches and visitors see "Something went wrong".
3. Race condition. Under READ COMMITTED two concurrent "yes" RSVPs both count the
   same committed rows and both pass, so capacity can be exceeded (the migration's
   comment claims the opposite).
4. Lowering an event's capacity below its current yes count was allowed, leaving
   it permanently over capacity.

Fix: capacity is checked in BEFORE triggers that lock the event row
(`SELECT ... FOR UPDATE`), so concurrent yes RSVPs for one event are serialized,
the count is scoped to that event, and the error text is 'Event full'.
Emails are trimmed and lower-cased in the database, not only in the browser.
*/

-- Plain RLS policies again: capacity is enforced by the triggers below.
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

CREATE OR REPLACE FUNCTION enforce_rsvp_capacity()
RETURNS trigger
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
  cap integer;
  taken integer;
BEGIN
  NEW.attendee_email := lower(trim(NEW.attendee_email));
  NEW.attendee_name := trim(NEW.attendee_name);
  IF NEW.attendee_name = '' OR NEW.attendee_email !~ '^[^\s@]+@[^\s@]+\.[^\s@]+$' THEN
    RAISE EXCEPTION 'Invalid RSVP: name and a valid email are required'
      USING ERRCODE = 'check_violation';
  END IF;

  IF NEW.status <> 'yes' THEN
    RETURN NEW;
  END IF;

  -- Lock the event row: concurrent yes RSVPs for this event wait here in turn.
  SELECT capacity INTO cap FROM events WHERE id = NEW.event_id FOR UPDATE;
  IF cap IS NULL OR cap = 0 THEN  -- missing event is left to the FK; 0 = unlimited
    RETURN NEW;
  END IF;

  -- Count other attendees only, so re-sending "yes" for the same email is not
  -- rejected on a full event.
  SELECT count(*) INTO taken
  FROM rsvps r
  WHERE r.event_id = NEW.event_id
    AND r.status = 'yes'
    AND r.attendee_email <> NEW.attendee_email;

  IF taken >= cap THEN
    RAISE EXCEPTION 'Event full' USING ERRCODE = 'check_violation';
  END IF;
  RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS rsvps_enforce_capacity ON rsvps;
CREATE TRIGGER rsvps_enforce_capacity
  BEFORE INSERT OR UPDATE ON rsvps
  FOR EACH ROW EXECUTE FUNCTION enforce_rsvp_capacity();

CREATE OR REPLACE FUNCTION enforce_event_capacity_floor()
RETURNS trigger
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
  taken integer;
BEGIN
  IF NEW.capacity > 0 AND (OLD.capacity = 0 OR NEW.capacity < OLD.capacity) THEN
    SELECT count(*) INTO taken FROM rsvps
    WHERE event_id = NEW.id AND status = 'yes';
    IF NEW.capacity < taken THEN
      RAISE EXCEPTION 'Capacity below current RSVPs (% yes)', taken
        USING ERRCODE = 'check_violation';
    END IF;
  END IF;
  RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS events_capacity_floor ON events;
CREATE TRIGGER events_capacity_floor
  BEFORE UPDATE OF capacity ON events
  FOR EACH ROW EXECUTE FUNCTION enforce_event_capacity_floor();

-- Normalize emails stored before this fix (same case-folding as the trigger).
UPDATE rsvps SET attendee_email = lower(trim(attendee_email))
WHERE attendee_email <> lower(trim(attendee_email));
