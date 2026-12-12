# Project memory

## Product intent & audience

- Event RSVP web app: visitors browse events, organizers manage them (CRUD), guests RSVP yes/no with name + email.
- Core entities: `Event` (title, description, date/time, location, capacity), `RSVP` (name, email, status yes/no, linked to event).
- Key behaviors: capacity enforcement blocks new "yes" RSVPs when full (client + server check), live yes-count vs. capacity, one RSVP per email (resubmission updates), friendly validation errors.
- Audience: small event hosts and attendees; needs to work out of the box with sample data.

## Brand personality & voice

- Friendly, approachable, helpful tone in UI copy and error messages ("Event full" notice, inline friendly errors).
- Simple and clean rather than corporate; lightweight polish over heavy theming.

## Visual design & UX direction

- Vite + React SPA; Tailwind CSS classes, lucide-react icons, `@/` path alias to `src/`.
- Layout: events list page (search, filter to events with open spots, past events grouped separately), event detail page with RSVP form + guest list, create/edit event form; delete requires confirmation.
- Event cards/detail show yes-count vs. capacity as a progress bar — amber when nearly full, red when full.
- Inline field-level validation errors; "Yes" button locks with an "Event full" banner at capacity.
- Guest list on detail page shows attendees and their responses.

## Decisions, constraints & rationale

- Stack: React (JSX) + Tailwind + lucide-react per global instructions; Supabase chosen as the persistent store.
- Capacity enforced server-side (Supabase) in addition to UI, so it can't be bypassed.
- RSVP keyed by email per event — resubmitting updates the existing response.
- Three sample events seeded, including one intentionally full (2/2) to demo capacity locking.
- No extra UI/icon packages unless necessary.

## Open questions & assumptions

- No authentication yet; assumes public read/write via Supabase. May need organizer auth for event management later.
- Unverified in running preview — RSVP flow tested by build/typecheck only; needs manual click-through.
- No rules yet for editing capacity below current yes-count, or canceling an event with existing RSVPs.
- Email verification not implemented; any syntactically valid email can RSVP.