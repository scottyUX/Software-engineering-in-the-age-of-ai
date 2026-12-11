# Week 9: Berfin Aksoy

- **Repo:** https://github.com/berfinaksoyy/event-rsvp-week9
- **App:** https://github.com/berfinaksoyy/event-rsvp-week9/tree/main/event-rsvp (README with prereqs, install, run, env)
- **Writeup:** https://github.com/berfinaksoyy/event-rsvp-week9/blob/main/writeup.md

## Summary
- Generated the Event RSVP app on bolt.new from `starter/PROMPT.md` in **1 iteration** (Express + local JSON storage + React/Vite).
- Found and fixed **3 issues** after export:
  1. `npm run dev` crashed because of an unclosed quote in `package.json` (fixed by hand)
  2. editing an event shifted its time by the UTC offset, e.g. 3 hours in Turkey (fixed with the agy AI agent)
  3. the server saved any client fields and allowed overwriting the event `id`, and it accepted invalid dates (fixed with agy)
- Before/after evidence for every issue is in `evidence/`.
