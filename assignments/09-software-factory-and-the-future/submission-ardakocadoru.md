# Week 9 Submission: Arda Kocadoru

**Repository:** https://github.com/ardakocadoru/week9-event-rsvp
**App and README:** https://github.com/ardakocadoru/week9-event-rsvp/tree/main/event-rsvp
**Write-up:** https://github.com/ardakocadoru/week9-event-rsvp/blob/main/writeup.md

- **Generated with bolt.new in 2 iterations:** one generation from the course prompt and one
  bug-fix prompt. Bolt's export is the first commit, unmodified, so every later change is visible.
- **8 issues found and fixed**, all reproduced on the untouched export first. Three by re-prompting
  Bolt: the app confirmed a spot that did not exist, told the last guest there was no room, and
  locked a full event for good. Five directly in the code, including a missing `npm start` and every
  attendee's email being visible to every visitor.
- **Tests:** 25 API tests. 8 failed on Bolt's second version, all pass now.
- **Run it:** `cd event-rsvp && npm install && npm run dev`, then open http://localhost:5173. No
  accounts, keys or environment variables needed.
