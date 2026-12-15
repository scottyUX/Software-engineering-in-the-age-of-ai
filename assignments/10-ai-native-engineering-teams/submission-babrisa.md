# Week 10 Submission: Barış Yıldız

**Project repository:** https://github.com/babrisa/job191-week10
**Writeup:** https://github.com/babrisa/job191-week10/blob/main/writeup.md

## Summary
Task-aware routing through one LiteLLM gateway: sentiment goes to a small local model (gemma3:4b), bug explanation to a stronger one (gemma3:12b), and any primary error or timeout falls back once to llama3.1:8b (no loop; 7 mocked tests plus two real forced-failure demos). Measured 10 inputs per task plus an always-strong baseline: local cost was $0; projected hosted cost uses LiteLLM list prices on the measured tokens. Routing makes easy requests about 69% cheaper, but overall savings range from 1.5% (50/50 mix) to 47% (99/1), because the hard task's output tokens dominate. The writeup also covers a neutral-sentiment quality gap on the small model and a prompt fix.
