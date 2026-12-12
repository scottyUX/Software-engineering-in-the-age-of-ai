# Week 10 — Gateway, Routing & Cost

Aymen Slimani — 2309115361

## 1. Routing + fallback config

All calls go through one choke point, `call_model()` in [`gateway_app.py`](gateway_app.py), via LiteLLM.

| Role | Model | Where | Price (USD / 1M tokens in / out) |
|---|---|---|---|
| `EASY_MODEL` (sentiment) | `ollama/llama3.1:8b` | local Ollama | $0 / $0 |
| `HARD_MODEL` (bug explanation) | `groq/openai/gpt-oss-120b` | Groq | $0.15 / $0.60 |
| `FALLBACK_MODEL` | `groq/openai/gpt-oss-20b` | Groq | $0.075 / $0.30 |

Rules:
- `route("easy")` → `EASY_MODEL`, `route("hard")` → `HARD_MODEL`, an unknown task raises `ValueError`.
- On any error or timeout (60 s, `num_retries=0` so the gateway, not the SDK, decides), `call_model` retries **once** on `FALLBACK_MODEL`.
  Loop guard: a call that is already a fallback, or that targets `FALLBACK_MODEL` itself, re-raises instead of falling back again.
- I picked a fallback on a **different provider** from the easy model, so if the local Ollama is down the easy task still gets answered. It is also cheaper than the hard model, so a fallback never costs more than the primary.
- Models and the timeout can be overridden with env vars (`EASY_MODEL`, `HARD_MODEL`, `FALLBACK_MODEL`, `LLM_TIMEOUT_S`). The key comes only from `GROQ_API_KEY` in the environment. **No key is in the repo.**

## 2. Results (20 routed runs + 10 baseline runs)

Produced by `python bench.py` → [`results.md`](results.md). Latency is wall-clock per call; the local model was warmed up once first, so the numbers don't include its cold start.

| Route | Model | n | p50 latency (s) | mean (s) | max (s) | total cost ($) | cost/request ($) |
|---|---|---|---|---|---|---|---|
| easy → EASY_MODEL | `ollama/llama3.1:8b` | 10 | 0.38 | 0.62 | 2.58 | 0.000000 | 0.0000000 |
| hard → HARD_MODEL | `groq/openai/gpt-oss-120b` | 10 | 1.90 | 1.93 | 2.60 | 0.004808 | 0.0004808 |
| easy → HARD_MODEL (baseline) | `groq/openai/gpt-oss-120b` | 10 | 0.51 | 0.51 | 0.70 | 0.000580 | 0.0000580 |

- Sentiment quality: llama3.1:8b got 9/10 against my hand labels, gpt-oss-120b got 10/10.
- **The fallback fired for real during the run.** Groq returned `RateLimitError` twice on `gpt-oss-120b`, and both requests were answered by `gpt-oss-20b`. Without the fallback, those two requests would have failed.
- Forced fallback check: `ollama/does-not-exist` → `NotFoundError` → `gpt-oss-20b` answered `positive`. The script asserts this.

## 3. Recommended policy and savings

**Policy:** send classification-style tasks (short answers from a fixed label set) to the local 8B model. Send open-ended reasoning/explanation to `gpt-oss-120b`. Fall back to `gpt-oss-20b` on any error.

- On these 20 requests, routing cost **$0.004808** vs **$0.005388** if everything used the strong model. That is **10.8% saved**. The saving is small because the bug explanations produce long outputs and dominate the bill. A sentiment call on the strong model costs only about $0.00006.
- The saving grows with the share of easy traffic. With a realistic 90% easy / 10% hard mix, the easy share costs $0 instead of $0.00058 per 10 calls. Per 1,000 requests: routed ≈ 100 × $0.00048 = **$0.048** vs always-strong ≈ 900 × $0.000058 + 100 × $0.00048 = **$0.100**, so about **52% saved**. Local inference is also faster: p50 0.38 s vs 0.51 s.
- The quality cost is 1 wrong label in 10. That is acceptable for sentiment. If a team needed higher accuracy, I would only send low-confidence/unparseable answers from the local model up to the strong model ("escalate on doubt"). I would not move the whole route.

## 4. What I learned

Once every model call goes through one function, cost, latency, failures and model choice turn into config instead of code scattered across the app. That's what makes it infrastructure. The rate limits I hit in a 30-call benchmark showed that hosted models do fail in normal use, so the fallback is a requirement, not an extra. The measurement also changed my expectations: I assumed routing would save most of the bill, but output length mattered more than model choice. You need real numbers per route before picking a policy. Finally, the gateway is the natural place for team rules (budgets, key handling, logging, which models are allowed), because it's the only place every call passes through.
