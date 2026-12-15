# Week 10: Berfin Aksoy

- **Repo:** https://github.com/berfinaksoyy/llm-gateway-week10
- **Writeup:** https://github.com/berfinaksoyy/llm-gateway-week10/blob/main/writeup.md
- **Results:** https://github.com/berfinaksoyy/llm-gateway-week10/blob/main/results/final-summary.md

## Summary
- **Routing via LiteLLM:** easy (sentiment) → `ollama/llama3.1:8b` (local, $0), hard (bug explanation) → `gemini/gemini-3.8-flash`; fallback → `ollama/llama3.1:8b` with a loop guard. The key is read only from `.env` and never committed.
- **Measured 20 runs per task:** local easy route 0.22 s avg, $0, 16/20 correct; Gemini hard route 17.6 s avg, $0.0033 per request.
- **Fallback in practice:** Gemini returned 503/timeouts on 12 of 20 hard requests that day, so the fallback really happened. The baseline attempt hit the free-tier 429 limit, so the easy-on-strong cost is estimated from a real request.
- **Recommended policy:** route easy tasks locally with an answer check, hard tasks to the strong model with fallback. Projected saving: 6% at a 50/50 mix, 37% at 90/10, plus about 80× lower latency for easy requests.
