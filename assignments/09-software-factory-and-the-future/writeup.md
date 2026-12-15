# Week 9 — The Software Factory: Event RSVP App Evaluation & Write-up

## 1. Generator Choice & Prompting Process
I used **bolt.new** to generate the full-stack Event RSVP application (`Gatherly`), targeting a React + Vite frontend and a Node.js + Express REST API backed by a JSON file store (`server/data/db.json`).

### Prompts Used
1. **Initial Generation Prompt:**
   > Build a full-stack Event RSVP web application using React (Vite) for the frontend and Node.js + Express with JSON file persistence (`server/data/db.json`) for the backend. Include event creation (title, description, date/time, location, capacity), an event list and detail view, RSVP submission (`yes` or `no` with attendee name and email), live `yes`/`no` counts and remaining capacity enforcement (blocking new `yes` RSVPs when full), duplicate email handling per event, and full CRUD operations for events.
2. **Follow-Up Refinement Prompt:**
   > Ensure that lowering an event's capacity during editing is rejected if the new capacity is below the current number of confirmed `"yes"` RSVPs, and persist all data across server restarts.

## 2. Architecture & Code Quality Evaluation
- **Strengths:** Clean separation between routing/handlers (`server/index.cjs`), input validation (`server/validate.cjs`), and file persistence (`server/db.cjs`). Case-insensitive email deduplication (`r.email.toLowerCase() === value.email.toLowerCase()`) and capacity enforcement (`HTTP 409 Event full`) worked out of the box.
- **Weaknesses Found During Testing & Audit:**
  1. **Past Event Dates Allowed:** `validateEvent()` only checked whether `new Date(dateTime)` was a valid timestamp, allowing users to create events scheduled in the past, and `createRsvp()` allowed new RSVPs on events that had already passed.
  2. **Missing Individual RSVP Cancellation Endpoint:** While each RSVP received a numeric `id` and `DELETE /api/events/:id` existed, there was no `DELETE /api/events/:id/rsvps/:rsvpId` route to cancel an individual RSVP and release its seat.

## 3. Bugs Fixed
1. **Enforced Future Event Dates & Blocked RSVPs on Past Events (`server/validate.cjs` & `server/index.cjs`):**
   - Added a future-timestamp check (`d.getTime() <= Date.now()`) in `validateEvent()` returning a `400` validation error (`"Event date and time must be in the future."`).
   - Added a check in `createRsvp()` rejecting RSVPs to already-passed events with `HTTP 400`.
2. **Added RSVP Deletion Endpoint (`server/index.cjs`):**
   - Implemented `DELETE /api/events/:id/rsvps/:rsvpId` (`deleteRsvp`), removing the matching RSVP record from `server/data/db.json`, persisting the change, and returning updated `yesCount`/`isFull` metrics.

## 4. Reflection: Software Factory vs. Agentic Coding
Browser-based app factories like `bolt.new` compress initial scaffolding, UI styling, and boilerplate CRUD wiring into minutes, making them ideal for rapid prototyping. However, generated code still misses domain edge cases (such as temporal validation and secondary resource deletion) that only surface through systematic manual testing and code inspection. Combining fast factory generation with local verification and targeted engineering fixes yields production-grade reliability far faster than writing everything from scratch.
