# Week 9 Submission: Efeblk

- **Repository:** https://github.com/Efeblk/week9-event-rsvp
- **App Directory:** https://github.com/Efeblk/week9-event-rsvp/tree/main/event-rsvp
- **README:** https://github.com/Efeblk/week9-event-rsvp/blob/main/event-rsvp/README.md
- **Writeup:** https://github.com/Efeblk/week9-event-rsvp/blob/main/writeup.md

## Summary
- **Generation:** Generated the Event RSVP app on **bolt.new** in 1 iteration using `starter/PROMPT.md` (Vite + React + TypeScript + Tailwind CSS + Supabase) and exported the unmodified source into `event-rsvp/` (commit `1d16151`).
- **Evaluation & Hand-Applied Fixes (commit `c47697f`):**
  1. **Stale UI state on Event Detail & RSVP list:** Replaced the `Event` object snapshot in `App.tsx` with `eventId` so editing from the detail page reflects immediately; added a `refreshKey` prop to `RsvpList` so "Who's responding" refreshes immediately on RSVP submission; cleared stale email-lookup state while editing the email field.
  2. **Capacity shrink below confirmed `"yes"` RSVPs:** Added `minCapacity` validation in `validation.ts` / `EventFormModal.tsx` / `App.tsx`, unit tests (`validation.test.ts`), and a PostgreSQL `BEFORE UPDATE OF capacity` trigger (`events_prevent_capacity_shrink`).
  3. **Direct-table write bypass & missing row lock in Supabase SQL:** Reproduced live overbooking via direct `rsvps` insert with the `anon` key; added hardening migration `20261207150000_harden_rsvp_capacity_and_rls.sql` revoking `INSERT/UPDATE/DELETE` on `rsvps` from `anon`/`authenticated`, adding `FOR UPDATE` locking on `events` in `rsvp_to_event`, and trimming `p_email` before regex validation.
  4. **Out-of-the-box lint errors & incomplete local setup docs:** Fixed 3 `@typescript-eslint/no-unused-vars` errors, added `.env.example`, and documented prerequisites, env vars, Supabase migrations, and local commands in `event-rsvp/README.md`.
- **Verification:** `npm test` (6 passed), `npm run lint` (0 errors), `npm run typecheck` (passed), `npm run build` (passed), and local `vite` dev server + live Supabase smoke check verified.
