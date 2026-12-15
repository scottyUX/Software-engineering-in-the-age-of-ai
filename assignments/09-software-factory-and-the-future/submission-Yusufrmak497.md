# Week 9 Submission — Yusuf Irmak

**Repository:** https://github.com/Yusufrmak497/event-rsvp-factory

Generated the Event RSVP app in bolt.new (React + Vite + Supabase) in 2 iterations, exported it into `event-rsvp/`, and tested it against the real database and in the browser. Found and fixed 7 issues: 2 by re-prompting Bolt (attendees of a full event couldn't update their own RSVP; attendee emails were public) and 5 by hand. One of the hand fixes was for a regression Bolt's own fix introduced: every event page broke.
`writeup.md` has the prompts, each issue with how it was found and fixed, and what I learned. `npm run check:db` re-runs the 5 database checks.
