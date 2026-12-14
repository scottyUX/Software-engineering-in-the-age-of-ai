/*
# Lock down RSVP writes: SECURITY DEFINER submit_rsvp + write-proof rsvps table

Fixes three reported capacity-bypass holes:

1. No->yes switch skipped the capacity check.
2. The REST API allowed direct anon INSERT/UPDATE/DELETE on `rsvps`, bypassing
   the function entirely.
3. Concurrent "yes" calls could both pass the count check (no locking).

1. Function Changes
- `submit_rsvp(p_event_id uuid, p_attendee_name text, p_attendee_email text,
  p_status text)` returns boolean — rebuilt as SECURITY DEFINER with
  `SET search_path = ''` (all object references fully qualified).
- Now locks the event row first (`SELECT ... FOR UPDATE` on public.events), so
  every RSVP for the same event serializes behind that lock; the count-then-
  write race is closed.
- Capacity is enforced on EVERY path to 'yes': brand-new RSVPs AND existing
  attendees switching from 'no' to 'yes'. When switching an existing row, the
  row's own current 'yes' is excluded from the count before comparing.
- Input validation added: attendee name must not be blank (max 120 chars),
  email must match a basic pattern and is normalized to lowercase/trimmed.
- Still raises 'Event is full' when capacity is reached, 'Event not found'
  for an unknown event id, and 'Invalid RSVP status' for anything but yes/no.
2. Security Changes
- `rsvps` becomes read-only through the data API: the INSERT, UPDATE, and
  DELETE RLS policies are dropped and the matching grants are revoked from
  `anon` and `authenticated`. SELECT remains, so the app can still display
  counts and attendee lists.
- submit_rsvp is SECURITY DEFINER and is now the ONLY write path for RSVPs.
- EXECUTE on submit_rsvp stays granted to `anon, authenticated` because the
  app has no sign-in; all other roles keep no access.
3. Data Changes
- Deletes events whose title starts with 'BUGTEST' (test data); their RSVPs
  are removed automatically by the existing ON DELETE CASCADE.
4. Important Notes
- The frontend already calls this function via RPC and needs no changes.
- Realtime remains enabled on `rsvps`; change notifications still respect the
  surviving SELECT policy.
*/

-- 1. Rebuild the function as the single, race-safe, validated write path
DROP FUNCTION IF EXISTS submit_rsvp(uuid, text, text, text);

CREATE OR REPLACE FUNCTION submit_rsvp(
  p_event_id uuid,
  p_attendee_name text,
  p_attendee_email text,
  p_status text
)
RETURNS boolean
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = ''
AS $$
DECLARE
  v_existing_id uuid;
  v_existing_status text;
  v_yes_count integer;
  v_capacity integer;
  v_email text;
  v_name text;
BEGIN
  -- Validate inputs at the boundary
  IF p_status NOT IN ('yes', 'no') THEN
    RAISE EXCEPTION 'Invalid RSVP status';
  END IF;

  v_name := trim(coalesce(p_attendee_name, ''));
  v_email := lower(trim(coalesce(p_attendee_email, '')));

  IF v_name = '' OR length(v_name) > 120 THEN
    RAISE EXCEPTION 'Please enter your name';
  END IF;

  IF v_email !~ '^[^[:space:]@]+@[^[:space:]@]+\.[^[:space:]@]+$' THEN
    RAISE EXCEPTION 'Please enter a valid email address';
  END IF;

  -- Serialize all RSVP writes for this event behind a row lock, so the
  -- capacity count below cannot be raced by a concurrent call
  SELECT capacity INTO v_capacity
  FROM public.events
  WHERE id = p_event_id
  FOR UPDATE;

  IF v_capacity IS NULL THEN
    RAISE EXCEPTION 'Event not found';
  END IF;

  -- Find any existing RSVP for this attendee on this event
  SELECT id, status INTO v_existing_id, v_existing_status
  FROM public.rsvps
  WHERE event_id = p_event_id AND attendee_email = v_email
  FOR UPDATE;

  IF v_existing_id IS NOT NULL THEN
    -- Capacity applies to switching an existing 'no' to 'yes' too
    IF p_status = 'yes' AND v_existing_status <> 'yes' THEN
      SELECT count(*) INTO v_yes_count
      FROM public.rsvps
      WHERE event_id = p_event_id AND status = 'yes' AND id <> v_existing_id;

      IF v_yes_count >= v_capacity THEN
        RAISE EXCEPTION 'Event is full';
      END IF;
    END IF;

    UPDATE public.rsvps
    SET attendee_name = v_name, status = p_status
    WHERE id = v_existing_id;
    RETURN true;
  END IF;

  -- New RSVP: enforce capacity before allowing a 'yes'
  IF p_status = 'yes' THEN
    SELECT count(*) INTO v_yes_count
    FROM public.rsvps
    WHERE event_id = p_event_id AND status = 'yes';

    IF v_yes_count >= v_capacity THEN
      RAISE EXCEPTION 'Event is full';
    END IF;
  END IF;

  INSERT INTO public.rsvps (event_id, attendee_name, attendee_email, status)
  VALUES (p_event_id, v_name, v_email, p_status);

  RETURN true;
END;
$$;

REVOKE EXECUTE ON FUNCTION submit_rsvp(uuid, text, text, text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION submit_rsvp(uuid, text, text, text) TO anon, authenticated;

-- 2. Make `rsvps` read-only through the data API; the function is the only
--    write path now
DROP POLICY IF EXISTS "rsvps_insert" ON rsvps;
DROP POLICY IF EXISTS "rsvps_update" ON rsvps;
DROP POLICY IF EXISTS "rsvps_delete" ON rsvps;

REVOKE INSERT, UPDATE, DELETE ON rsvps FROM anon, authenticated;

-- 3. Remove test data
DELETE FROM events WHERE title LIKE 'BUGTEST%';
