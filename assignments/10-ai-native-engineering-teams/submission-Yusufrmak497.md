# Week 10 Submission — Yusuf Irmak

**Repository:** https://github.com/Yusufrmak497/llm-gateway-routing

Easy task (sentiment) routes to local `ollama/llama3.2:3b` ($0, 0.15 s), hard task (bug explanation) to `gemini/gemini-3-flash-preview` ($0.0028, 6.4 s), through one LiteLLM choke point with a single, loop-guarded, cross-provider fallback (9 offline tests pass).
Routing saved 18% vs. always-strong on a 50/50 mix (46% at 80% easy traffic); the free-tier quota triggered 23 real 429 → local fallbacks, documented in `writeup.md` and `results/`.
