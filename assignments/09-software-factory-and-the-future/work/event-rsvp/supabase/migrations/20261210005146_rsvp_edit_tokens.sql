/*
# Secret edit tokens for RSVPs (anti-hijack + privacy)

1. Modified Tables
- `rsvps`
  - New column `edit_token` (text): a random secret generated when the RSVP is
    created. It is returned exactly once by the submit function and stored in
    the guest's own browser; it is never readable through the public API.
  - Existing rows are backfilled with a random token so every reply has one.

2. New Functions
- `rsvp_submit(p_event_id, p_name, p_email, p_status, p_token)` (SECURITY DEFINER):
  - Creates an RSVP if none exists for that event + email, generating a new
    token and returning it.
  - If one exists, the caller must supply the matching token; the reply is
    then updated and the same token returned.
  - Without the correct token the call fails with the friendly message
    "This email has already replied to this event." — so one visitor cannot
    overwrite or probe another visitor's reply.
  - Validates name, email format, and status server-side. The existing
    capacity trigger still fires, so full events reject extra "yes" replies.

3. Security (lockdown of direct table access)
- Direct INSERT / UPDATE / DELETE on `rsvps` is revoked from `anon` and
  `authenticated`: all writes now go through `rsvp_submit`.
- SELECT is restricted to the public columns only (id, event_id, name, status,
  created_at). The `email` and `edit_token` columns are no longer readable by
  the anon key, so guest emails and tokens are never exposed.
- EXECUTE on `rsvp_submit` is granted to `anon` and `authenticated` (and
  revoked from PUBLIC) since it is the only public write path.
- No RLS policy changes: the existing policies remain; the new restrictions
  are enforced by column-level grants plus the SECURITY DEFINER function.

4. Notes
- Tokens are generated with the built-in gen_random_uuid() (hex, dashes
  stripped), so no extension is needed.
*/

-- 1. Token column + backfill for existing replies.
ALTER TABLE rsvps ADD COLUMN IF NOT EXISTS edit_token text;

UPDATE rsvps SET edit_token = replace(gen_random_uuid()::text, '-', '')
WHERE edit_token IS NULL;

ALTER TABLE rsvps ALTER COLUMN edit_token SET NOT NULL;

-- 2. Submit function: create or (token-gated) update an RSVP.
CREATE OR REPLACE FUNCTION rsvp_submit(
  p_event_id uuid,
  p_name text,
  p_email text,
  p_status text,
  p_token text DEFAULT NULL
)
RETURNS text
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
  existing_id uuid;
  existing_token text;
  new_token text;
BEGIN
  IF p_name IS NULL OR btrim(p_name) = '' THEN
    RAISE EXCEPTION 'Please enter your name.';
  END IF;
  IF p_email IS NULL OR p_email !~ '^[^[:space:]@]+@[^[:space:]@]+\.[^[:space:]@]+$' THEN
    RAISE EXCEPTION 'Please enter a valid email address.';
  END IF;
  IF p_status NOT IN ('yes', 'no') THEN
    RAISE EXCEPTION 'Please choose Yes or No.';
  END IF;
  IF NOT EXISTS (SELECT 1 FROM events WHERE id = p_event_id) THEN
    RAISE EXCEPTION 'Event not found.';
  END IF;

  SELECT id, edit_token INTO existing_id, existing_token
  FROM rsvps
  WHERE event_id = p_event_id AND email = lower(p_email);

  IF existing_id IS NOT NULL THEN
    IF p_token IS NULL OR existing_token IS NULL OR p_token <> existing_token THEN
      RAISE EXCEPTION 'This email has already replied to this event.';
    END IF;
    UPDATE rsvps
    SET name = btrim(p_name), status = p_status
    WHERE id = existing_id;
    RETURN existing_token;
  END IF;

  new_token := replace(gen_random_uuid()::text, '-', '');
  INSERT INTO rsvps (event_id, name, email, status, edit_token)
  VALUES (p_event_id, btrim(p_name), lower(p_email), p_status, new_token);
  RETURN new_token;
END;
$$;

-- 3. Lock down direct table access; expose only the public columns.
REVOKE INSERT, UPDATE, DELETE ON rsvps FROM anon, authenticated;
REVOKE SELECT ON rsvps FROM anon, authenticated;
GRANT SELECT (id, event_id, name, status, created_at) ON rsvps TO anon, authenticated;

-- 4. The function is the only public write path.
REVOKE EXECUTE ON FUNCTION rsvp_submit(uuid, text, text, text, text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION rsvp_submit(uuid, text, text, text, text) TO anon, authenticated;