/*
# Fix capacity trigger (hand-written after reviewing Bolt's output)

Two bugs in `enforce_rsvp_capacity()` from 20261210004554:

1. **A confirmed guest on a full event could not update their own reply.**
   The "already counted" check looked for ANOTHER row with the same email
   (`id <> NEW.id`), but `(event_id, email)` is unique, so that row never
   exists. An UPDATE that keeps status 'yes' (e.g. fixing a typo in the name)
   counted the guest's own row against capacity and failed with "Event full".
   Fix: an UPDATE of a row that was already 'yes' for the same event is
   already counted, so it is allowed; the count excludes the row itself.

2. **Two simultaneous "yes" replies could overbook an event.**
   Each transaction counted committed 'yes' rows without any lock, so two
   concurrent inserts both saw "1 spot left" and both succeeded.
   Fix: lock the event row (`SELECT ... FOR UPDATE`) before counting, so
   capacity checks for the same event run one at a time.
*/

CREATE OR REPLACE FUNCTION enforce_rsvp_capacity()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
  event_capacity integer;
  yes_count integer;
BEGIN
  IF NEW.status <> 'yes' THEN
    RETURN NEW;
  END IF;

  -- Already counted: the row was 'yes' for this event before the update.
  IF TG_OP = 'UPDATE' AND OLD.status = 'yes' AND OLD.event_id = NEW.event_id THEN
    RETURN NEW;
  END IF;

  -- Serialize capacity checks per event.
  SELECT capacity INTO event_capacity FROM events WHERE id = NEW.event_id FOR UPDATE;
  IF NOT FOUND THEN
    RAISE EXCEPTION 'Event not found';
  END IF;
  IF event_capacity <= 0 THEN
    RETURN NEW; -- 0 means unlimited
  END IF;

  SELECT COUNT(*) INTO yes_count
  FROM rsvps
  WHERE event_id = NEW.event_id AND status = 'yes' AND id <> NEW.id;

  IF yes_count >= event_capacity THEN
    RAISE EXCEPTION 'Event full: this event has reached its capacity of % attendees', event_capacity
      USING ERRCODE = 'check_violation';
  END IF;

  RETURN NEW;
END;
$$;
