# Project memory

## Product intent & audience

- Event RSVP web app: hosts manage events (CRUD); visitors RSVP yes/no with name + email.
- Key rules: capacity enforcement (block "yes" when full, show "Event full"), live yes-count vs. capacity, unique email per event updates existing RSVP rather than duplicating.
- Capacity can't be edited below current attendee count.
- Audience: general local use; must run out of the box with no cloud services.

## Brand personality & voice

- Friendly, approachable copy; error messages are helpful and human (e.g., "Event full", friendly inline validation).
- Confirmation pop-up before destructive delete (since RSVPs cascade).

## Visual design & UX direction

- Vite + React + Tailwind; icons from `lucide-react`; `@/` path alias to `src/`.
- Typography: Inter (body) + Sora (display) via font imports.
- Events list: card grid with per-card "X / capacity going" count, "Event full" badge, search box filtering by title or location.
- Event detail: capacity progress bar with yes/no counts and spots remaining; RSVP form with Yes/No toggle and attendee list.
- Create/edit form: inline friendly validation errors (missing fields, invalid dates, capacity < 1).
- Client + server both enforce validation and capacity (concurrency-safe on server).

## Decisions, constraints & rationale

- Backend: Node.js + Express with local JSON file persistence (`server/data/db.json`), survives restarts; no external DB per user requirement.
- Project is ESM (`"type": "module"`), so server entry files use `.cjs` extension.
- Optional env vars: port and data-file location.
- API verified end-to-end (CRUD, validation, capacity blocking); typecheck and build pass.
- Surface: events list, event detail + RSVP form, create/edit event form; delete cascades RSVPs.

## Open questions & assumptions

- Assumes single-user local deployment; no auth or multi-tenant support.
- Attendee emails not verified; anyone can RSVP with any email.
- No pagination for events/RSVPs; fine for small local datasets.