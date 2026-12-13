# Project memory

## Product intent & audience

- Event RSVP web app: organizers create/manage events (CRUD); visitors RSVP yes/no with name + email.
- Audience: small groups/communities; trusted, link-shared usage (no auth currently).
- Key behaviors: capacity enforcement (block yes RSVPs when full, show "Event full"), live count of yes RSVPs vs capacity, upsert RSVP by email (repeat response updates, doesn't duplicate), switching yes→no frees a spot.

## Brand personality & voice

- Friendly, approachable copy ("Yes, I'll be there" / "No, I can't make it").
- Errors are human-readable, not raw validation dumps.

## Visual design & UX direction

- Clean, simple UI; Tailwind styling, lucide-react icons.
- Three core views: events list (cards with "X / Y going" counts), event detail + RSVP form, create/edit event form.
- "Create event" as top-right button on home; Edit/Delete on event page with delete confirmation.
- Date/time via picker inputs; inline friendly validation messages.

## Decisions, constraints & rationale

- Stack: Vite + React (JSX), Tailwind, lucide-react, `@/` path alias.
- Persistence: Supabase (platform-provisioned); accessed via Vite env vars with the public key — no `.env` committed; keep keys out of source.
- Two tables: `events` (title, description, date/time, location, capacity int) and `rsvps` (name, email, status yes/no, linked event).
- Capacity enforced server-side/database-level for yes RSVPs; no responses always allowed.
- Typecheck + build verified passing; README documents local run (`npm install`, `npm run dev`).
- No authentication — anyone with the link can manage events; acceptable for trusted-group scope.

## Open questions & assumptions

- No auth: fine for now, but organizer-only management (accounts/roles) may be wanted later.
- Email uniqueness per event assumed (upsert by email + event).
- No notifications/emails on RSVP yet; not requested.