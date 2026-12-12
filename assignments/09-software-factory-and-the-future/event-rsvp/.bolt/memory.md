# Project memory

## Product intent & audience

- Event RSVP app: hosts create/manage events; visitors RSVP yes/no with name + email.
- Core flows: events list, event detail + RSVP form, create/edit event form.
- Capacity enforcement is a hard requirement: block new "yes" RSVPs when full; show "Event full".
- One RSVP per email per event; resubmitting updates the existing response.
- Persistent storage via Supabase (events + rsvps tables).

## Brand personality & voice

- Friendly, approachable, helpful — error and confirmation messages are conversational, not technical.

## Visual design & UX direction

- Card-based events list; each card shows date, location, and a live "X / capacity going" badge that turns red with "Event full" at capacity.
- Event detail uses a progress bar visualizing yes RSVPs vs. capacity.
- Delete actions require a confirmation step.
- Lucide icons for logos/iconography; Tailwind for styling; `@/` path alias for imports (per `.bolt/prompt` conventions).

## Decisions, constraints & rationale

- Vite + React stack; Supabase chosen for persistence.
- Capacity enforced server-side (database-level) so it holds under concurrent RSVPs, not just in the UI.
- Build and type-check verified passing; run locally via `npm install` + `npm run dev`; README documents setup.

## Open questions & assumptions

- No authentication: assumed open, anonymous RSVP by name/email.
- No host authentication; edit/delete accessible from event pages — may need auth/permissioning later.
- Email validation is format-only; no verification or notification emails sent.
- Assumed events are single-session with one date/time (no recurring or multi-slot support).