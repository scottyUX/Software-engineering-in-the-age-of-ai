# Week 8 Submission: Barış Yıldız

**Project repository:** https://github.com/babrisa/job191-week8
**Writeup:** https://github.com/babrisa/job191-week8/blob/main/writeup.md

## Summary
- **Concurrent agents:** two Claude Code agents ran at the same time in separate git worktrees (`task-a` shopping list, `task-b` tag filter). Their transcript timestamps overlap. Both landed; the one merge conflict (both appended to `test_main.py`) was resolved and documented.
- **Generator–critic loop** on task 3 (ingredient scaling): critic 1 **REVISE** (mixed numbers wrong, unbounded factor), revision 1 → critic 2 APPROVE with a wrong-output finding → revision 2 → critic 3 **sign-off**. Three critic rounds and two revision rounds, all verbatim in `gen-critic/`.
- Autonomy table and supervision notes in the writeup. `pytest -q` on main: 22 passed.
