# Week 9 submission: Berke Eren Akçay

Repository: https://github.com/berkekcay/event-rsvp-factory (the app is in `event-rsvp/`)

- **Generate:** one bolt.new prompt (the starter `PROMPT.md`, unchanged) produced a React,
  Vite and Supabase app with a capacity-checking database function. The first commit is the
  unchanged export.
- **Evaluate and fix:** six issues found, each its own commit.
  1. The public key could write RSVPs directly and skip the capacity rule. On the live
     database a capacity-1 event took 3 "yes".
  2. Every visitor received every guest's email.
  3. Capacity could be edited below the people already attending.
  4. A full event hid the form, so nobody could give a seat back.
  5. The attendance count went stale after an RSVP.
  6. `npm run lint` failed although Bolt said the checks pass.

  The database fixes are a hand-written migration that I applied by re-prompting Bolt. The
  frontend fixes are by hand.
- **Proof:** live demos before and after, database tests on PGlite acting as the public
  `anon` role (4 of 6 fail on Bolt's version, 6 of 6 pass after), and screenshots, all in
  `evidence/`.

README with prerequisites, environment, migrations and commands:
[event-rsvp/README.md](https://github.com/berkekcay/event-rsvp-factory/blob/main/event-rsvp/README.md).
Prompts, iterations, fixes and what I learned:
[writeup.md](https://github.com/berkekcay/event-rsvp-factory/blob/main/writeup.md).
