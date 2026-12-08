# Week 9 — The Software Factory: Dilara Gültekin

- **Repository:** https://github.com/dilaragultekin/week9-event-rsvp
- **App + README:** https://github.com/dilaragultekin/week9-event-rsvp/tree/main/event-rsvp
- **Write-up:** https://github.com/dilaragultekin/week9-event-rsvp/blob/main/event-rsvp/writeup.md

## Generate
bolt.new (free plan), one prompt: the course `starter/PROMPT.md` unchanged. Result: React + TypeScript + Vite + Tailwind
with a Supabase database. It compiles, passes lint and runs in Bolt's preview ("Event full" works). Bolt used up the
free monthly tokens in that run, so all fixes were made **by hand**. The first commit is Bolt's export, unchanged.

## Evaluate & fix
Bolt's schema was rebuilt on a local PostgreSQL and attacked as Supabase's public `anon` role:
**5/5 attacks worked before, 0/5 after**; 11 normal-use checks pass both before and after.

| # | Issue in the generated app | Fix |
|---|---|---|
| 1 | Anyone could overwrite another person's RSVP (upsert on email + public UPDATE/DELETE) | RSVPs insert-only for the public |
| 2 | Every attendee's email readable by anyone and shown on the page | column-level privileges, names only |
| 3 | Two simultaneous "yes" RSVPs overbook the last spot (1 capacity → 2 attendees) | lock the event row in the trigger |
| 4 | Capacity could be edited below the people already going | trigger rejects it |
| 5 | RSVPs accepted for past events | trigger + UI close RSVPs |
| – | No README; UI promised a non-existent waitlist | README written; text fixed |
