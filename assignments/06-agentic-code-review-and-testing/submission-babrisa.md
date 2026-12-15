# Week 6 Submission: Barış Yıldız

**Project repository:** https://github.com/babrisa/job191-week6
**Writeup:** https://github.com/babrisa/job191-week6/blob/main/writeup.md

## Summary
- Guardrails: ruff + black (`pyproject.toml`), `make check`, and GitHub Actions CI (ruff → black --check → pytest). A deliberately failing test turns CI red (closed demo PR #3).
- Two features, each on its own branch and PR: [#1 streak](https://github.com/babrisa/job191-week6/pull/1) and [#2 validation](https://github.com/babrisa/job191-week6/pull/2). Each has three commits: agent one-shot → my line-by-line review fixes → fixes from the AI review.
- AI reviewer: a separate Claude Code reviewer agent (used instead of CodeRabbit), posted verbatim on each PR. It found two real issues I missed; my review found design and test-flakiness issues it didn't.
- Writeup has the guardrail docs and a human-vs-AI comparison per PR.
