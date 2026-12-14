# Week 9 Writeup: The Software Factory, Generate & Critique

**Name:** Parwana Babakarkhil
**Generator:** [bolt.new](https://bolt.new/) (free plan). Bolt picked React 18 + TypeScript + Vite + Tailwind, with "Bolt Database" (Supabase/Postgres) for storage.
**App:** [`event-rsvp/`](event-rsvp/): setup steps are in its [README](event-rsvp/README.md)
**Evidence:** [`evidence/`](evidence/)

---

## 1. Prompts and iterations

**2 Bolt iterations**, then 3 fixes by hand. The full prompts are in
[`evidence/bolt-prompts.md`](evidence/bolt-prompts.md).

| # | Prompt | What Bolt did |
|---|---|---|
| 1 | The unmodified `starter/PROMPT.md` | Generated the whole app in about 3 minutes: 2 tables, RLS policies, a `submit_rsvp` database function, list/detail/create/edit views, live counts and a README. Its build passed. It said capacity "can't be bypassed". |
| 2 | My bug report with the 3 capacity holes I found, plus what to change (lock the event row, check capacity on every path to "yes", make the function the only write path) | Wrote one new migration. My probe confirmed the fix (§2, Issue 1). |

One generation produced a working app that met the scope. Every serious problem
came from **checking Bolt's claims**: reading its code and testing it.

---

## 2. Issues found and how I fixed them

| # | Issue | Type | How fixed |
|---|---|---|---|
| 1 | Capacity not enforced: 3 "yes" on a capacity-1 event | Bug + security | **Re-prompting Bolt** (iteration 2) |
| 2 | Editing an event moves it 3 hours earlier on every save | Bug | **By hand** |
| 3 | Every attendee's email is shown on the public page | Privacy | **By hand** |
| 4 | Past dates accepted; capacity could be edited below the number of people already going | Missing validation | **By hand** |
| 5 | README said "nothing to set up", but a clone has no `.env`; 3 lint errors | Incomplete/DX | **By hand** |

### Issue 1: Capacity could be exceeded (re-prompted Bolt)
Bolt's summary said: *"The check runs in the database itself, so it can't be bypassed by two people
RSVPing at the same moment."* I tested that claim using only the public anon key that ships
in the frontend ([`capacity-probe-before.txt`](evidence/capacity-probe-before.txt)):

- **No→yes switch skipped the check.** In `submit_rsvp`, the path for an *existing* RSVP did
  `UPDATE … RETURN true` before any capacity check. Answering "no" and then "yes" always got in.
- **The function could be skipped completely.** The RLS policies gave `anon` INSERT/UPDATE/DELETE on
  `rsvps`, so `POST /rest/v1/rsvps {status:"yes"}` returned **201**.
- **Not race-safe.** The function counted "yes" rows without locking anything, so two parallel
  calls could both see a free spot.

Result: **3 "yes" RSVPs on an event with capacity 1.**

**Fix (Bolt, iteration 2):** a new migration. `submit_rsvp` now locks the event row first
(`SELECT … FOR UPDATE`) and checks capacity on *both* paths to "yes". It is now `SECURITY DEFINER`, and
the anon INSERT/UPDATE/DELETE policies and grants on `rsvps` are removed, so the function
is the only way to write an RSVP. It also validates the name and email on the server.

**Verified** with the same probe ([`capacity-probe-after.txt`](evidence/capacity-probe-after.txt)):
the no→yes switch now returns `400 Event is full`, direct REST writes return `401 permission denied`,
and **10 concurrent "yes" requests on a capacity-3 event → exactly 3 accepted**.

### Issue 2: Event time shifted by the UTC offset on every edit (by hand)
`EventForm` filled the `datetime-local` input with `new Date(starts_at).toISOString().slice(0, 16)`.
That is **UTC**, but the input is read back as **local** time. In Istanbul (UTC+3), opening
*Edit* and pressing *Save* without changing anything moved the event **3 hours earlier, every
time** ([`timezone-shift-demo.txt`](evidence/timezone-shift-demo.txt)):

```
created  : 2026-12-05T19:00 -> 2026-12-05T16:00:00.000Z
edit #1  : form shows 2026-12-05T16:00 -> saved 2026-12-05T13:00:00.000Z
edit #2  : form shows 2026-12-05T13:00 -> saved 2026-12-05T10:00:00.000Z
fixed    : form shows 2026-12-05T19:00 -> saved 2026-12-05T16:00:00.000Z
```

This bug is invisible in Bolt's preview if you only create events, and invisible to anyone in UTC.
**Fix:** `toLocalInputValue()` in `src/lib/validation.ts` formats the date in local time. I
also added vitest tests that run with `TZ=Europe/Istanbul` (`npm test`, 7 passing,
[`vitest-after.txt`](evidence/vitest-after.txt)).

### Issue 3: Attendee emails exposed on the public page (by hand)
The app has no login, yet the event page listed every RSVP **with its email address**, so anyone
could collect them. **Fix:** `fetchRsvps` no longer selects `attendee_email`, and the list shows
names and status only. *Limitation:* the `rsvps` table is still readable through the Supabase
API, so full privacy would need a column-level grant or a view (next step, noted in the README).

### Issue 4: Missing validation (by hand)
New events could be created **in the past**. Capacity could be edited down to, for example, 2 while 5
people were already going, which leaves the event over capacity. **Fix:** `validateEventFields()`
rejects past dates for new or changed dates. It still allows editing other fields of a past event,
and it rejects a capacity lower than the current "yes" count, with friendly messages. Tests cover each case.

### Issue 5: README / developer experience (by hand)
Bolt's README said the database was "already configured, nothing to set up". That is only true
inside Bolt: `.env` is git-ignored (correctly), so a fresh clone crashes with "Missing Supabase
configuration". **Fix:** new README with prerequisites, install, env table, run and scripts, plus
`.env.example`. I also fixed 3 ESLint errors in the generated code: unused variables, and
`deletingId` was set but never read. It now blocks double deletes.

**Checks after all fixes:** `npm run typecheck` ✓, `npm run lint` ✓ (was 3 errors), `npm run build` ✓,
`npm test` 7/7 ✓.

---

## 3. What I learned

Generating the app took about 3 minutes and gave a polished UI, a database schema and even an
atomic database function. Writing that by hand would have taken me hours. Evaluating it took
longer than generating it, and that is where the real work was. The most dangerous bug was
in the exact feature Bolt said was safe ("can't be bypassed"), and I only caught it because I
attacked the API instead of trusting the summary or the green build. Re-prompting worked well once I
gave Bolt a precise, reproducible bug report. It fixed the issue in one try. I still had to verify the
fix myself, because Bolt admitted it could not run my anon-key test. If this app had to *improve itself*
with minimal human input, the first thing to break would be **its own verification**: the
generator writes the code, judges its own summary and tests only the happy path. It would keep
shipping "fixed" features with holes like the capacity bypass, or drift like the time-zone shift,
since that bug is invisible in UTC. The guardrail I would add is an **independent acceptance gate that
the agent cannot edit**: adversarial tests against the real API (capacity under concurrency, the
anon-key write paths, TZ≠UTC round-trips), and blocking deploys and schema/RLS changes until they pass
and a human approves.
