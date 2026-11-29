/*
# Pin search_path on submit_rsvp function

1. Changes
- Re-creates `submit_rsvp` with `SET search_path = ''` so all table and column
  references resolve explicitly against `public`. This closes a privilege
  escalation vector where a malicious schema earlier in the search path could
  shadow the function's table lookups.
- Logic and behavior are unchanged: same parameters, same capacity check, same
  update-or-insert behavior.
2. Security
- Fixes the `function_search_path_mutable` linter warning.
- Grants remain: EXECUTE for `anon` and `authenticated` only.
*/

DROP FUNCTION IF EXISTS submit_rsvp(uuid, text, text, text);

CREATE OR REPLACE FUNCTION submit_rsvp(
  p_event_id uuid,
  p_attendee_name text,
  p_attendee_email text,
  p_status text
)
RETURNS boolean
LANGUAGE plpgsql
SET search_path = ''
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
  FROM public.rsvps
  WHERE event_id = p_event_id AND attendee_email = lower(trim(p_attendee_email))
  FOR UPDATE;

  IF v_existing_id IS NOT NULL THEN
    UPDATE public.rsvps
    SET attendee_name = trim(p_attendee_name), status = p_status
    WHERE id = v_existing_id;
    RETURN true;
  END IF;

  IF p_status = 'yes' THEN
    SELECT capacity INTO v_capacity FROM public.events WHERE id = p_event_id;
    IF v_capacity IS NULL THEN
      RAISE EXCEPTION 'Event not found';
    END IF;

    SELECT count(*) INTO v_yes_count
    FROM public.rsvps
    WHERE event_id = p_event_id AND status = 'yes';

    IF v_yes_count >= v_capacity THEN
      RAISE EXCEPTION 'Event is full';
    END IF;
  END IF;

  INSERT INTO public.rsvps (event_id, attendee_name, attendee_email, status)
  VALUES (p_event_id, trim(p_attendee_name), lower(trim(p_attendee_email)), p_status);

  RETURN true;
END;
$$;

GRANT EXECUTE ON FUNCTION submit_rsvp(uuid, text, text, text) TO anon, authenticated;
