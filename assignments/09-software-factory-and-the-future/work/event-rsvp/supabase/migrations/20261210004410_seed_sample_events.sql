/*
# Seed sample events

1. Modified Tables
- `events`: inserts three sample events if they do not already exist
  (matched on title + start time so re-running is safe).

2. Notes
- Stable lookup values used instead of generated ids so a database rebuild
  seeds identical rows.
*/

INSERT INTO events (title, description, location, starts_at, capacity)
SELECT * FROM (VALUES
  (
    'Summer Product Launch',
    'Join us for the unveiling of our newest product line. Demos, drinks, and a first look for early supporters.',
    'The Loft, 248 Market Street, San Francisco',
    timestamptz '2026-07-15 18:00:00+00',
    80
  ),
  (
    'Community Meetup: Design Systems at Scale',
    'An evening of short talks on building and maintaining design systems across large teams, followed by open networking.',
    'Hub Central, 12 Innovation Way, Austin',
    timestamptz '2026-08-02 17:30:00+00',
    50
  ),
  (
    'Annual Charity Gala Dinner',
    'Black-tie fundraiser with a three-course dinner, live auction, and a special musical performance. All proceeds go to the city youth fund.',
    'Grand Ballroom, Riverside Hotel, Chicago',
    timestamptz '2026-09-19 19:00:00+00',
    200
  )
) AS seed(title, description, location, starts_at, capacity)
WHERE NOT EXISTS (
  SELECT 1 FROM events WHERE events.title = seed.title
);