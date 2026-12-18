# Project memory

## Product intent & audience

- App: "RSVPly" — small Event RSVP app for event hosts and general visitors.
- Core flows: browse events list → open event detail → RSVP yes/no with name+email; hosts create/edit/delete events.
- Capacity-constrained events: yes RSVPs blocked when full; no RSVPs always allowed.

## Brand personality & voice

- Friendly, approachable tone; validation errors phrased conversationally (e.g. "Please give your event a title").

## Visual design & UX direction

- Card-based event list; each card shows date, location, and a yes-RSVPs-vs-capacity progress bar.
- Progress bar turns red with an "Event full" badge at capacity.
- Empty state for zero events; live attendee list on detail page; live count updates.
- Inline validation with friendly messages; confirmation step before event deletion.
- Detail page has Yes/No toggle for RSVP; edit/delete buttons on detail.

## Decisions, constraints & rationale

- Stack: Vite + React (JSX, Tailwind, lucide-react icons per `.bolt/prompt` conventions).
- Backend: Supabase (Postgres tables for events and RSVPs); persistent shared storage.
- Capacity enforced at the database level (not just UI); verified by testing a full event directly — second "yes" was rejected as intended.
- RSVP keyed by (event, email): same email re-RSVPing updates their existing response instead of duplicating.
- Static imports preferred; avoided unnecessary dynamic-import workaround after cleanup.

## Open questions & assumptions

- No auth required; anonymous visitors can RSVP and (implicitly) manage events — assume single-tenant/simple usage.
- Email format validated client-side; assume Supabase/anon key is the intended public access pattern for the database.
- Whether hosts need any protection (e.g., admin gate for edit/delete) is unresolved.