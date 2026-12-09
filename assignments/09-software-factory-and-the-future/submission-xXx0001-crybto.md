# Week 9 Submission (The Software Factory): Riza Arslan

**Repository:** https://github.com/xXx0001-crybto/week9-event-rsvp

Generated the Event RSVP app with bolt.new (one prompt, no follow-ups), then evaluated and fixed it.

| Deliverable | Link |
|---|---|
| App source and README (prereqs, install, run, env) | [`event-rsvp/`](https://github.com/xXx0001-crybto/week9-event-rsvp/tree/main/event-rsvp) · [`README.md`](https://github.com/xXx0001-crybto/week9-event-rsvp/blob/main/event-rsvp/README.md) |
| Writeup (prompt, iterations, issues and fixes, what I learned) | [`writeup.md`](https://github.com/xXx0001-crybto/week9-event-rsvp/blob/main/writeup.md) |
| Evidence (database checks before and after, UI test) | [`docs/evidence/`](https://github.com/xXx0001-crybto/week9-event-rsvp/tree/main/docs/evidence) |

- **Generation:** 1 prompt (the course's starter prompt), 1 iteration. The first commit is the untouched export.
- **Issues found and fixed in code (not by re-prompting Bolt):** type-check failure hidden by the build; overbooking race on the last seat; duplicate RSVPs by email letter case and capacity cut below attendance; validation only in the browser; every guest email readable by any visitor.
- **Evidence:** the same database checks pass 2 of 10 on Bolt's original schema and 13 of 13 after the fixes; CI (type check, lint, tests, build, database checks) is green.
