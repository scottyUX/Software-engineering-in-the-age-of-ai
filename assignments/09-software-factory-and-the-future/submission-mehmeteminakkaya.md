# Week 9 Software Factory Submission: Mehmet Emin Akkaya

Repository: https://github.com/mehmeteminakkaya/week9-event-rsvp
Writeup: https://github.com/mehmeteminakkaya/week9-event-rsvp/blob/main/writeup.md

- **App:** `event-rsvp/` — FastAPI + SQLite backend and a vanilla-JS single-page UI. Event CRUD (title, description, date/time, location, capacity), RSVP yes/no with name + email, live `yes_count / capacity` with an "Event full" badge, persistent storage, field-level validation, no env vars or external services.
- **Generation:** the starter `PROMPT.md` was sent verbatim to an AI agent as a single generation request; the review/fix round was by hand. **Deviation, stated in the writeup:** Bolt.new requires an interactive browser session with account credits, which was not available here, so the same prompt was given to an AI agent instead of the Bolt platform. The `PROMPT.md` text can be pasted into bolt.new to replace the export.
- **Issues found and fixed (3 classes, 9 failing tests against v1, 14 passing after):**
  1. **Capacity counted every RSVP, not only `yes`** — a `no` could fill an event (next `yes` got 409) and a `no` was refused when the event was full. Now only `status == "yes"` counts.
  2. **API validation was missing** — invalid emails, `status: "maybe"`, blank names/titles, `capacity: 0` and unparseable dates were accepted. Pydantic validators now reject them with 422.
  3. **Editing could lower capacity below the current `yes` count** — an event could show `2/1` and refuse everyone. `PUT` now returns 409 naming the current count.
- v1's own 5 happy-path tests all passed; every defect surfaced only from testing the rules the prompt states. `python -m pytest` in `event-rsvp/` → 14 passed.

Details and the "what I learned" reflection: [writeup.md](https://github.com/mehmeteminakkaya/week9-event-rsvp/blob/main/writeup.md)
