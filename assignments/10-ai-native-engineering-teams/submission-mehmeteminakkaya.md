# Week 10 AI-Native Engineering Teams Submission: Mehmet Emin Akkaya

Repository: https://github.com/mehmeteminakkaya/week10-llm-gateway
Writeup: https://github.com/mehmeteminakkaya/week10-llm-gateway/blob/main/writeup.md

- **Gateway + routing (`gateway_app.py`):** every call goes through one LiteLLM choke point. `easy` (sentiment) → `ollama/llama3.1:8b`; `hard` (bug explanation) → `ollama/qwen2.5-coder:7b`; `FALLBACK_MODEL` = `ollama/llama3.1:8b`. Model ids are environment-overridable; **no keys are committed** (hosted providers read their key from the environment).
- **Fallback:** any primary error/timeout falls back **exactly once**; a failing fallback raises, and if the primary *is* the fallback and fails it raises immediately. Depth is a constant, so no retry loop is possible. Every call returns a `CallResult` with `model_used`, latency, token counts, cost and `fallback_used`.
- **Measurement (`measure.py` → `results.md`, 10 inputs per task):**

| Route | Model | n | Fallbacks | Mean | Median | Max | Prompt tok | Completion tok | Measured cost |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| easy | llama3.1:8b (local) | 10 | 0 | 2.55 s | 0.09 s | 17.05 s | 347 | 21 | $0 |
| hard | qwen2.5-coder:7b (local) | 10 | 0 | 7.88 s | 5.98 s | 17.92 s | 645 | 2236 | $0 |

  First calls include model load (17–18 s); medians are warm. No hosted key was available, so the dollars are $0 locally and the hosted table is a projection at published list prices (gpt-4o-mini easy / gpt-4o hard): $0.024038 routed vs $0.025050 always-strong — **~4% saving**, because hard output tokens dominate the bill.
- **Policy:** keep the easy/hard split (latency win, ~0.09 s easy), cap hard output (~220 tokens; 25–30% of the hard bill), trial `gpt-4o-mini` for hard if a blind quality check passes (~10x cheaper at these token counts), keep the single fallback and alert on `fallback_used`, re-measure after any model/prompt change.
- 9 unit tests (routing, unknown task, fallback, no-loop, primary==fallback, cost/token reporting, LiteLLM response parsing).

Details and the "what I learned" reflection: [writeup.md](https://github.com/mehmeteminakkaya/week10-llm-gateway/blob/main/writeup.md)
