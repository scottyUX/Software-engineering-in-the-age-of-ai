# Week 9 Submission: Mohamad Abdullah Abd

**Project repository:** https://github.com/mohamad-abdullah-710/week9-software-factory

This public repository contains the Event RSVP app ("RSVPly", React + Vite + Bolt Database) that bolt.new generated from the starter prompt, exported unmodified into `event-rsvp/` and then evaluated by running it locally. I found and fixed two real issues in two iterations — every "yes" RSVP failing with `relation "events" does not exist` (fixed by re-prompting Bolt) and new events not appearing until a refresh, which caused duplicates and stale counts (fixed by hand) — and documented an open-database security gap. `event-rsvp/README.md` covers prerequisites, install, environment variables and running; `writeup.md` has the prompts, iterations, fixes and what I learned.
