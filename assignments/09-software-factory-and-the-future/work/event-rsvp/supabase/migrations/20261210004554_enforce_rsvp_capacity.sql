/*
# Enforce yes/no RSVPs and capacity

1. Modified Tables
- `rsvps`
  - `status` is now restricted to 'yes' or 'no'. Existing 'maybe' rows are
    migrated to 'no' before the check is tightened. The check constraint is
    replaced with one that only allows 'yes' | 'no'.
2. New Functions
- `enforce_rsvp_capacity()` (trigger function, PL/pgSQL):
  - On INSERT or UPDATE of an `rsvps` row, if the resulting status is 'yes',
    count how many 'yes' RSVPs that event already has and compare against the
    event's capacity. If the event is at capacity and this row is not already
    one of the counted 'yes' rows (i.e. it is a new or newly-flipped row), the
    write is rejected with a clear error message.
  - Capacity of 0 means unlimited and is never blocked.
3. Security
- No policy or grant changes: existing RLS policies and grants remain in force.
  The trigger runs with table privileges and simply rejects over-capacity
  writes for every role, including the anon-key frontend.

4. Notes
- The check is enforced in the database, so it cannot be bypassed by calling
  the Data API directly.
- 'maybe' rows are preserved as 'no' rather than deleted, so no guest data is
  lost.
*/

-- 1. Migrate any existing 'maybe' replies to 'no' before tightening the rule.
UPDATE rsvps SET status = 'no' WHERE status = 'maybe';

-- 2. Replace the status check constraint with a yes/no-only version.
ALTER TABLE rsvps DROP CONSTRAINT rsvps_status_check;
ALTER TABLE rsvps ADD CONSTRAINT rsvps_status_check CHECK (status IN ('yes', 'no'));

-- 3. Capacity enforcement trigger.
CREATE OR REPLACE FUNCTION enforce_rsvp_capacity()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
  event_capacity integer;
  yes_count integer;
  already_counted boolean;
BEGIN
  IF NEW.status <> 'yes' THEN
    RETURN NEW;
  END IF;

  SELECT capacity INTO event_capacity FROM events WHERE id = NEW.event_id;
  IF event_capacity IS NULL THEN
    RAISE EXCEPTION 'Event not found';
  END IF;
  IF event_capacity <= 0 THEN
    RETURN NEW; -- 0 means unlimited
  END IF;

  -- Is this row already counted among the event's existing yes RSVPs
  -- (i.e. an update that keeps status 'yes')?
  SELECT EXISTS (
    SELECT 1 FROM rsvps
    WHERE event_id = NEW.event_id
      AND email = NEW.email
      AND status = 'yes'
      AND id <> NEW.id
  ) INTO already_counted;

  SELECT COUNT(*) INTO yes_count FROM rsvps WHERE event_id = NEW.event_id AND status = 'yes';

  IF yes_count >= event_capacity AND NOT already_counted THEN
    RAISE EXCEPTION 'Event full: this event has reached its capacity of % attendees', event_capacity
      USING ERRCODE = 'check_violation';
  END IF;

  RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS rsvps_capacity_trigger ON rsvps;
CREATE TRIGGER rsvps_capacity_trigger
BEFORE INSERT OR UPDATE ON rsvps
FOR EACH ROW EXECUTE FUNCTION enforce_rsvp_capacity();