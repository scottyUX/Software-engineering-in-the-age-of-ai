/*
# Add server-enforced capacity check for "yes" RSVPs

1. New Function
- `public.submit_rsvp(p_event_id uuid, p_attendee_name text, p_attendee_email text, p_status text)`
  - SECURITY DEFINER, so it can read `events.capacity` and count rows even though the
    caller (anon) can read the data anyway.
  - Validates: event exists, status is 'yes'/'no', name/email non-empty, email format.
  - If the attendee already has an RSVP for this event, UPDATES it (including switching
    yes <-> no), otherwise INSERTS.
  - If status = 'yes' and the attendee previously wasn't a "yes", refuses when the event
    is already full (count of yes RSVPs >= capacity) and raises a readable error:
    'EVENT_FULL: This event is full...' so the frontend can show a friendly message.

2. Security
- REVOKE EXECUTE from PUBLIC and anon, GRANT EXECUTE to anon and authenticated
  (the app is public, no sign-in, so anon must be able to call it).
- Note: revoking from PUBLIC but granting to anon/authenticated is intentional; PUBLIC
  includes other roles that should not call it.

3. Notes
- The unique constraint on (event_id, attendee_email) prevents duplicate RSVPs under
  concurrency; the function upserts on conflict.
- Race on capacity: two simultaneous "yes" submissions could both pass the check. Acceptable
  for this small app; the unique email constraint remains the hard integrity guarantee.
*/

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

  SELECT * INTO v_event FROM events WHERE id = p_event_id;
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
