# Week 9 Submission: Ezzgiturann

**Repository:** https://github.com/Ezzgiturann/week9-event-rsvp
**Writeup:** https://github.com/Ezzgiturann/week9-event-rsvp/blob/main/writeup.md

- **Generate:** the starter `PROMPT.md` pasted unchanged into bolt.new; 1 prompt, 1 version. The free plan ran out of tokens before Bolt could check its own output, so the export did not compile and evaluation/fixes were done by hand. The first commit is Bolt's export, unchanged.
- **Issues found and fixed (4):** duplicate/missing imports that broke the dev build and would crash the edit page (`vite build` still passed; build now type-checks first); capacity bypass, where the public anon key could insert RSVPs directly (capacity 1 → 4 "yes"); every attendee's e-mail readable by anyone; capacity could be lowered below the yes count. Before/after API runs are in `evidence/`.
- **Run:** React + Vite + local Supabase (Docker); see `event-rsvp/README.md`.
