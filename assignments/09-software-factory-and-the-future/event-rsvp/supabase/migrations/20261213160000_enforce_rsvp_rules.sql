/*
# Enforce RSVP rules in the database (Week 9 review fixes)

The generated migration enforced capacity only in the browser ("counting yes
RSVPs before inserting"). Two browsers with a stale view, or any client calling
the public REST API with the anon key, could therefore push "yes" RSVPs past
capacity. These triggers make the database the source of truth.

1. ISSUE-01 Capacity: BEFORE INSERT/UPDATE trigger on rsvps.
   - Locks the parent event row (SELECT ... FOR UPDATE) so concurrent "yes"
     RSVPs for the same event are serialized, then counts existing "yes" rows.
   - Raises 'event_full' when a new/changed "yes" would exceed capacity.
   - SECURITY DEFINER so the count always sees every RSVP, even if RLS is
     tightened later (e.g. attendees can no longer read other people's rows).
2. ISSUE-02 Capacity edit: BEFORE UPDATE trigger on events.
   - Raises 'capacity_below_attendees' if capacity drops below current yes count.
3. ISSUE-03 Email normalization: emails are stored trimmed + lower-cased, so
   the existing UNIQUE (event_id, email) is effectively case-insensitive.
   Existing case-variant duplicates are NOT deleted (see step 3 below).
4. Whitespace-only names/titles/locations are rejected (CHECK ... NOT VALID,
   so existing rows are not re-checked).
*/

-- 3. Normalize existing emails without deleting anything.
--    Within each (event_id, normalized email) group only ONE row is normalized:
--    the row that is already normalized if there is one, otherwise the oldest.
--    Other case-variant duplicates are kept unchanged, so this UPDATE can never
--    violate UNIQUE (event_id, email) and no existing row is removed.
WITH ranked AS (
  SELECT
    id,
    lower(btrim(email)) AS norm,
    row_number() OVER (
      PARTITION BY event_id, lower(btrim(email))
      ORDER BY (email = lower(btrim(email))) DESC, created_at, id
    ) AS rn
  FROM rsvps
)
UPDATE rsvps r
SET email = ranked.norm
FROM ranked
WHERE r.id = ranked.id
  AND ranked.rn = 1
  AND r.email <> ranked.norm;

CREATE OR REPLACE FUNCTION public.enforce_rsvp_rules()
RETURNS trigger
LANGUAGE plpgsql
SECURITY DEFINER -- count ALL rsvps and lock the event regardless of the caller's RLS view
SET search_path = public
AS $$
DECLARE
  v_capacity integer;
  v_yes integer;
BEGIN
  NEW.email := lower(btrim(NEW.email));
  NEW.attendee_name := btrim(NEW.attendee_name);

  IF NEW.status = 'yes' AND (
       TG_OP = 'INSERT'
       OR OLD.status IS DISTINCT FROM 'yes'
       OR OLD.event_id IS DISTINCT FROM NEW.event_id
     ) THEN
    -- Row lock on the event serializes concurrent RSVPs for the same event.
    SELECT capacity INTO v_capacity
    FROM events
    WHERE id = NEW.event_id
    FOR UPDATE;

    IF v_capacity IS NULL THEN
      RETURN NEW; -- FK constraint reports the missing event
    END IF;

    SELECT count(*) INTO v_yes
    FROM rsvps
    WHERE event_id = NEW.event_id
      AND status = 'yes'
      AND id <> NEW.id;

    IF v_yes >= v_capacity THEN
      RAISE EXCEPTION 'event_full: event % has reached its capacity of %', NEW.event_id, v_capacity
        USING ERRCODE = 'check_violation';
    END IF;
  END IF;

  RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS rsvps_enforce_rules ON rsvps;
CREATE TRIGGER rsvps_enforce_rules
BEFORE INSERT OR UPDATE ON rsvps
FOR EACH ROW EXECUTE FUNCTION public.enforce_rsvp_rules();

CREATE OR REPLACE FUNCTION public.enforce_event_capacity_floor()
RETURNS trigger
LANGUAGE plpgsql
SECURITY DEFINER -- count ALL yes RSVPs regardless of the caller's RLS view
SET search_path = public
AS $$
DECLARE
  v_yes integer;
BEGIN
  IF NEW.capacity < OLD.capacity THEN
    SELECT count(*) INTO v_yes
    FROM rsvps
    WHERE event_id = NEW.id AND status = 'yes';

    IF NEW.capacity < v_yes THEN
      RAISE EXCEPTION 'capacity_below_attendees: % people are already going', v_yes
        USING ERRCODE = 'check_violation';
    END IF;
  END IF;
  RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS events_enforce_capacity_floor ON events;
CREATE TRIGGER events_enforce_capacity_floor
BEFORE UPDATE OF capacity ON events
FOR EACH ROW EXECUTE FUNCTION public.enforce_event_capacity_floor();

-- 4. Reject whitespace-only required text for new/updated rows.
ALTER TABLE events DROP CONSTRAINT IF EXISTS events_title_not_blank;
ALTER TABLE events ADD CONSTRAINT events_title_not_blank CHECK (btrim(title) <> '') NOT VALID;
ALTER TABLE events DROP CONSTRAINT IF EXISTS events_location_not_blank;
ALTER TABLE events ADD CONSTRAINT events_location_not_blank CHECK (btrim(location) <> '') NOT VALID;
ALTER TABLE rsvps DROP CONSTRAINT IF EXISTS rsvps_name_not_blank;
ALTER TABLE rsvps ADD CONSTRAINT rsvps_name_not_blank CHECK (btrim(attendee_name) <> '') NOT VALID;
