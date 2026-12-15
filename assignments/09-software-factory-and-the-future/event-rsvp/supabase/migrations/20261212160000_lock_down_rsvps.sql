/*
# Hand fix (not generated): close capacity bypass, race, and email exposure

1. Capacity bypass: anon had direct INSERT/UPDATE/DELETE on rsvps, so anyone with the
   public anon key could skip submit_rsvp() and insert "yes" past capacity (verified: 3/2).
   -> Revoke direct writes; all RSVP writes go through the SECURITY DEFINER function.
2. Race: two concurrent "yes" calls could both pass the count check.
   -> Lock the event row (FOR UPDATE) so capacity checks for one event run one at a time.
3. Privacy: anon could SELECT every attendee_email.
   -> Column-level grant: anon can read RSVPs but not the email column.
*/

DROP POLICY IF EXISTS "Public can create rsvps" ON rsvps;
DROP POLICY IF EXISTS "Public can update rsvps" ON rsvps;
DROP POLICY IF EXISTS "Public can delete rsvps" ON rsvps;
REVOKE INSERT, UPDATE, DELETE ON rsvps FROM anon, authenticated;

REVOKE SELECT ON rsvps FROM anon, authenticated;
GRANT SELECT (id, event_id, attendee_name, status, created_at) ON rsvps TO anon, authenticated;

CREATE OR REPLACE FUNCTION public.submit_rsvp(
  p_event_id uuid,
  p_attendee_name text,
  p_attendee_email text,
  p_status text
)
RETURNS rsvps
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
  v_event events;
  v_existing rsvps;
  v_yes_count integer;
  v_clean_email text;
BEGIN
  IF p_status NOT IN ('yes', 'no') THEN
    RAISE EXCEPTION 'INVALID_STATUS: Please choose Yes or No.';
  END IF;

  SELECT * INTO v_event FROM events WHERE id = p_event_id FOR UPDATE;
  IF NOT FOUND THEN
    RAISE EXCEPTION 'NOT_FOUND: This event no longer exists.';
  END IF;

  IF trim(p_attendee_name) = '' THEN
    RAISE EXCEPTION 'MISSING_NAME: Please enter your name.';
  END IF;

  v_clean_email := lower(trim(p_attendee_email));
  IF v_clean_email !~ '^[^@\s]+@[^@\s]+\.[^@\s]+$' THEN
    RAISE EXCEPTION 'INVALID_EMAIL: Please enter a valid email address.';
  END IF;

  SELECT * INTO v_existing FROM rsvps
  WHERE event_id = p_event_id AND attendee_email = v_clean_email;

  IF p_status = 'yes' THEN
    SELECT count(*) INTO v_yes_count FROM rsvps
    WHERE event_id = p_event_id AND status = 'yes'
      AND (v_existing.id IS NULL OR rsvps.id <> v_existing.id);
    IF v_yes_count >= v_event.capacity THEN
      RAISE EXCEPTION 'EVENT_FULL: Sorry, this event is full.';
    END IF;
  END IF;

  IF v_existing.id IS NOT NULL THEN
    UPDATE rsvps
    SET attendee_name = trim(p_attendee_name), status = p_status
    WHERE id = v_existing.id
    RETURNING * INTO v_existing;
  ELSE
    INSERT INTO rsvps (event_id, attendee_name, attendee_email, status)
    VALUES (p_event_id, trim(p_attendee_name), v_clean_email, p_status)
    RETURNING * INTO v_existing;
  END IF;

  RETURN v_existing;
END;
$$;

REVOKE EXECUTE ON FUNCTION public.submit_rsvp(uuid, text, text, text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.submit_rsvp(uuid, text, text, text) TO anon, authenticated;
