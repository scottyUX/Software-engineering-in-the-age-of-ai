# Bolt prompt #2: verification (diagnostic message, not a development iteration), sent as-is

This is the second message sent to Bolt, sent before prompt #3 (`bolt-prompt-3-migration.md`).
It asked Bolt to check whether the review's database objects existed. Live tests at about
15:23 UTC had shown that the new database rules were not active. It does not change code
or data, so it is not counted as a development iteration. Its result is not recorded in
this repository. After it, prompt #3 was sent, and Bolt applied the migration.

````text
Please run this query against the project's database and show me the raw result:

SELECT 'trigger' AS kind, tgname AS name FROM pg_trigger
WHERE tgname IN ('rsvps_enforce_rules','events_enforce_capacity_floor')
UNION ALL
SELECT 'function', proname FROM pg_proc
WHERE proname IN ('enforce_rsvp_rules','enforce_event_capacity_floor')
UNION ALL
SELECT 'constraint', conname FROM pg_constraint
WHERE conname IN ('events_title_not_blank','events_location_not_blank','rsvps_name_not_blank');

Also tell me the Supabase project URL this Bolt project is connected to (only the https://<ref>.supabase.co part, not any keys).
````
