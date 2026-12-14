/*
# Enable realtime updates for the rsvps table

1. Changes
- Adds `rsvps` to the `supabase_realtime` publication so the frontend receives
  a notification whenever an RSVP is inserted, updated, or deleted.
2. Why
- The event list and event detail page subscribe to RSVP changes with the
  Supabase client so the "going" counts stay live without a manual refresh.
  The subscription only delivers events for tables in this publication.
3. Security
- Realtime respects RLS, so anonymous clients only ever receive change
  notifications for rows they are already allowed to read. No policy changes.
*/

DO $$
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM pg_publication_tables
    WHERE pubname = 'supabase_realtime' AND tablename = 'rsvps'
  ) THEN
    ALTER PUBLICATION supabase_realtime ADD TABLE rsvps;
  END IF;
END $$;
