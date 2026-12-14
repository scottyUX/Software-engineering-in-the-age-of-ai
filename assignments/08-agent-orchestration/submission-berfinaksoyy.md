# Week 8 Submission — Agent Orchestration: The Recipe Box Sprint

(Submitted as Week 7 on 16 Nov, before the course swapped weeks 7 and 8.)

Repository: https://github.com/berfinaksoyy/recipe-box-week7
Writeup: https://github.com/berfinaksoyy/recipe-box-week7/blob/main/writeup.md

- **Part I:** tasks 1 (shopping list) and 2 (tag filter) ran in two Antigravity CLI agents at the same time, each in its own git worktree (`task-a`, `task-b`). Both landed in `main`; merging the second produced a real conflict in `test_main.py`, resolved by keeping both test blocks.
- **Part II:** task 3 (ingredient scaling) with a generator–critic loop against `docs/RUBRIC.md`: 5 critic rounds and 3 generator revision rounds, ending with **VERDICT: APPROVE** in round 5. A "fresh eyes" critic found an HTTP 500 crash after an early approval, and round 4 caught two regressions; the loop paused when the agent quota ran out and was completed after the reset. 33 tests pass. Transcripts are in `docs/transcripts/`.
- The writeup covers worktree setup, collisions and risks, autonomy levels and supervision, and what I learned.
