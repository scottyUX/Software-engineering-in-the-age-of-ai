# Project memory

## Product intent & audience

- Event RSVP app: organizers manage events (CRUD); visitors RSVP yes/no with name + email.
- Key requirements: capacity enforcement ("Event full" once yes-count reaches capacity), live attending vs. capacity counts, basic validation with friendly error messages.
- Three core surfaces: events list, event detail + RSVP form, create/edit event form.

## Brand personality & voice

- Clean, simple, friendly; approachable microcopy for errors and empty states (e.g., "Event full" badge, decline-always note).

## Visual design & UX direction

- React SPA with client-side routing (react-router); pages: home (events list), event detail, event form.
- Events list uses cards showing date, location, attending/capacity progress bar, and "Event full" badge; prominent "Create event" CTA.
- Event detail shows full info, guest list, and RSVP form (name, email, yes/no).
- Delete flows use a confirmation step; validation errors shown inline per field.
- Stack: Vite + React + TypeScript, Tailwind, lucide-react icons, Supabase client for persistence.

## Decisions, constraints & rationale

- Persistence via Supabase (Postgres) with tables for `events` and `rsvps`; public anon read/write — no auth, per app scope.
- Capacity enforced at the database level (guard in Postgres) so concurrent RSVPs can't overbook; UI shows "Event full" but declines always allowed.
- Re-RSVP with the same email updates the existing response instead of creating a duplicate (email treated as attendee identity per event).
- PostgREST inserts use `Prefer: return=representation` to get a usable response body.
- Run locally: `npm install && npm run dev` → http://localhost:5173. Production build and typecheck verified passing.

## Open questions & assumptions

- No authentication/authorization: anyone can create, edit, or delete events — acceptable for now, may need admin controls later.
- Email uniqueness per event assumed (upsert semantics); no email verification.
- Capacity `0` or unset edge cases not explicitly specified; current behavior follows DB guard.
- Timezone handling for event date/time not yet specified beyond simple datetime input.