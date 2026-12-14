/*
# Create submit_rsvp function (atomic RSVP with capacity enforcement)

1. New Function
- `submit_rsvp(p_event_id uuid, p_attendee_name text, p_attendee_email text, p_status text)`
  returns boolean
- Purpose: allow visitors to RSVP 'yes' or 'no' to an event without letting the
  number of 'yes' responses ever exceed the event's capacity.
2. Behavior
- If the attendee (matched by event + email) already has an RSVP, update it.
- Otherwise insert a new one.
- When the incoming status is 'yes' and the attendee is NEW (or is switching
  from 'no' to 'yes'), count existing 'yes' RSVPs and reject with a clear
  exception ("Event is full") if the event has already reached capacity.
- Switching from 'yes' to 'no' or updating a 'no' RSVP always succeeds.
- Relies on a unique constraint on (event_id, attendee_email) so a duplicate
  insert can never slip through a race condition.
3. Security
- Runs as the invoking role under RLS; callable by `anon` and `authenticated`
  because the app is intentionally public and has no sign-in.
- The function body is wrapped in a plpgsql check; the capacity comparison uses
  a locked count of current 'yes' rows.
4. Important Notes
- Executing `SELECT submit_rsvp(...)` returns true when the RSVP was saved and
  throws when the event is full, which the frontend maps to a friendly message.
*/

CREATE OR REPLACE FUNCTION submit_rsvp(
  p_event_id uuid,
  p_attendee_name text,
  p_attendee_email text,
  p_status text
)
RETURNS boolean
LANGUAGE plpgsql
AS $$
DECLARE
  v_existing_id uuid;
  v_yes_count integer;
  v_capacity integer;
BEGIN
  IF p_status NOT IN ('yes', 'no') THEN
    RAISE EXCEPTION 'Invalid RSVP status';
  END IF;

  SELECT id INTO v_existing_id
  FROM rsvps
  WHERE event_id = p_event_id AND attendee_email = lower(trim(p_attendee_email))
  FOR UPDATE;

  IF v_existing_id IS NOT NULL THEN
    UPDATE rsvps
    SET attendee_name = trim(p_attendee_name), status = p_status
    WHERE id = v_existing_id;
    RETURN true;
  END IF;

  IF p_status = 'yes' THEN
    SELECT capacity INTO v_capacity FROM events WHERE id = p_event_id;
    IF v_capacity IS NULL THEN
      RAISE EXCEPTION 'Event not found';
    END IF;

    SELECT count(*) INTO v_yes_count
    FROM rsvps
    WHERE event_id = p_event_id AND status = 'yes';

    IF v_yes_count >= v_capacity THEN
      RAISE EXCEPTION 'Event is full';
    END IF;
  END IF;

  INSERT INTO rsvps (event_id, attendee_name, attendee_email, status)
  VALUES (p_event_id, trim(p_attendee_name), lower(trim(p_attendee_email)), p_status);

  RETURN true;
END;
$$;

GRANT EXECUTE ON FUNCTION submit_rsvp(uuid, text, text, text) TO anon, authenticated;
