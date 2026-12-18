# Week 10 Submission: Ezzgiturann

**Repository:** https://github.com/Ezzgiturann/week10-llm-gateway
**Writeup:** https://github.com/Ezzgiturann/week10-llm-gateway/blob/main/writeup.md

- **Routing (LiteLLM, all local via Ollama, no keys committed):** easy (sentiment) → `llama3.2:1b`, hard (bug explanation) → `llama3.1:8b`. Unknown tasks are rejected.
- **Fallback:** any error or timeout → `gemma4:e4b-it-qat`, once. Tested live with a timeout, a missing model, and both models down (raises instead of looping). 4 unit tests.
- **Measurement:** 10 inputs per task plus two baselines (`results/runs.csv`). The 1B model is 4.6× faster on bug explanations but right only ~2/10 (8B: 9/10). On sentiment it never says "neutral" (7/10 vs 9/10).
- **Policy:** bug explanations always go to the strong model; sentiment goes to the cheap model only if positive/negative is enough. With hosted-price proxies (gpt-4o-mini / gpt-4o), savings vs "always strong" are ~3% at a 50/50 mix and ~38% at 95% easy traffic, because the hard route's long outputs dominate spend.
