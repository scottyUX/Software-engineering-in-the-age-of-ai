BEGIN;

CREATE OR REPLACE FUNCTION enforce_rsvp_capacity()
RETURNS trigger AS $$
DECLARE
  event_capacity integer;
  yes_count integer;
BEGIN
  IF NEW.status <> 'yes' THEN
    RETURN NEW;
  END IF;

  SELECT capacity INTO event_capacity
  FROM public.events
  WHERE id = NEW.event_id
  FOR NO KEY UPDATE;

  IF NOT FOUND THEN
    RAISE EXCEPTION 'Event not found';
  END IF;

  SELECT count(*) INTO yes_count
  FROM public.rsvps
  WHERE event_id = NEW.event_id
    AND status = 'yes'
    AND id <> NEW.id;

  IF yes_count >= event_capacity THEN
    RAISE EXCEPTION 'Event full'
      USING ERRCODE = 'P0001';
  END IF;

  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS rsvps_capacity_trigger
ON public.rsvps;

CREATE TRIGGER rsvps_capacity_trigger
BEFORE INSERT OR UPDATE OF status, event_id
ON public.rsvps
FOR EACH ROW
EXECUTE FUNCTION enforce_rsvp_capacity();

CREATE OR REPLACE FUNCTION enforce_event_capacity()
RETURNS trigger AS $$
DECLARE
  yes_count integer;
BEGIN
  SELECT count(*) INTO yes_count
  FROM public.rsvps
  WHERE event_id = NEW.id
    AND status = 'yes';

  IF NEW.capacity < yes_count THEN
    RAISE EXCEPTION
      'Capacity cannot be lower than confirmed attendance'
      USING ERRCODE = 'P0001';
  END IF;

  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS events_capacity_trigger
ON public.events;

CREATE TRIGGER events_capacity_trigger
BEFORE UPDATE OF capacity ON public.events
FOR EACH ROW
EXECUTE FUNCTION enforce_event_capacity();

COMMIT;
