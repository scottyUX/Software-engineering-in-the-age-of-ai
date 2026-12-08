BEGIN;

DO $$
DECLARE
  test_event uuid;
  attendee_a uuid;
  attendee_b uuid;
  attendee_c uuid;
  current_capacity integer;
  confirmed_count integer;
BEGIN
  INSERT INTO public.events
    (title, description, starts_at, location, capacity)
  VALUES
    ('Automated regression test', 'Temporary test data',
     now() + interval '1 day', 'Test location', 2)
  RETURNING id INTO test_event;

  RAISE NOTICE 'PASS T01: Event creation';

  INSERT INTO public.rsvps
    (event_id, attendee_name, attendee_email, status)
  VALUES
    (test_event, 'Alice', 'alice@example.com', 'yes')
  RETURNING id INTO attendee_a;

  INSERT INTO public.rsvps
    (event_id, attendee_name, attendee_email, status)
  VALUES
    (test_event, 'Bob', 'bob@example.com', 'yes')
  RETURNING id INTO attendee_b;

  RAISE NOTICE 'PASS T02: RSVPs accepted within capacity';

  BEGIN
    INSERT INTO public.rsvps
      (event_id, attendee_name, attendee_email, status)
    VALUES
      (test_event, 'Charlie', 'charlie@example.com', 'yes');

    RAISE EXCEPTION 'FAIL: Overbooking accepted';
  EXCEPTION WHEN raise_exception THEN
    IF SQLERRM <> 'Event full' THEN
      RAISE;
    END IF;
  END;

  RAISE NOTICE 'PASS T03: Overbooking rejected';

  BEGIN
    UPDATE public.events
    SET capacity = 1
    WHERE id = test_event;

    RAISE EXCEPTION 'FAIL: Invalid capacity accepted';
  EXCEPTION WHEN raise_exception THEN
    IF SQLERRM <> 'Capacity cannot be lower than confirmed attendance' THEN
      RAISE;
    END IF;
  END;

  RAISE NOTICE 'PASS T04: Invalid capacity reduction rejected';

  UPDATE public.events
  SET capacity = 3
  WHERE id = test_event;

  UPDATE public.events
  SET capacity = 2
  WHERE id = test_event;

  SELECT capacity INTO current_capacity
  FROM public.events WHERE id = test_event;

  IF current_capacity <> 2 THEN
    RAISE EXCEPTION 'FAIL: Valid capacity update';
  END IF;

  RAISE NOTICE 'PASS T05: Valid capacity changes accepted';

  INSERT INTO public.rsvps
    (event_id, attendee_name, attendee_email, status)
  VALUES
    (test_event, 'Charlie', 'charlie@example.com', 'no')
  RETURNING id INTO attendee_c;

  RAISE NOTICE 'PASS T06: No RSVP accepted when full';

  BEGIN
    UPDATE public.rsvps
    SET status = 'yes'
    WHERE id = attendee_c;

    RAISE EXCEPTION 'FAIL: No-to-Yes overbooking accepted';
  EXCEPTION WHEN raise_exception THEN
    IF SQLERRM <> 'Event full' THEN
      RAISE;
    END IF;
  END;

  RAISE NOTICE 'PASS T07: No-to-Yes overbooking rejected';

  UPDATE public.rsvps
  SET status = 'no'
  WHERE id = attendee_a;

  UPDATE public.rsvps
  SET status = 'yes'
  WHERE id = attendee_c;

  SELECT count(*) INTO confirmed_count
  FROM public.rsvps
  WHERE event_id = test_event AND status = 'yes';

  IF confirmed_count <> 2 THEN
    RAISE EXCEPTION 'FAIL: Released capacity not reused';
  END IF;

  RAISE NOTICE 'PASS T08: Released capacity can be reused';

  DELETE FROM public.events WHERE id = test_event;

  IF EXISTS (
    SELECT 1 FROM public.rsvps WHERE event_id = test_event
  ) THEN
    RAISE EXCEPTION 'FAIL: Cascade deletion';
  END IF;

  RAISE NOTICE 'PASS T09: Cascade deletion';
  RAISE NOTICE 'ALL 9 DATABASE REGRESSION TESTS PASSED';
END;
$$;

SELECT 'ALL 9 DATABASE REGRESSION TESTS PASSED' AS result;

ROLLBACK;
