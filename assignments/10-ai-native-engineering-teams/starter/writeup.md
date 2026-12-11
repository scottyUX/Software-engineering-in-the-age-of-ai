# Week 10 — AI-Native Teams: Gateway, Routing & Fallback Writeup

## 1. Architecture & Routing Design
All LLM requests pass through a single choke point (`call_model()` and `route()` in `gateway_app.py`) backed by LiteLLM. Rather than scattering raw provider calls across application functions, tasks are classified by complexity and routed dynamically:

- **Easy Route (`classify_sentiment`) → `groq/openai/gpt-oss-20b`:** Single-word sentiment classification requires minimal reasoning depth and tight output token budgets, making a compact, low-latency model ideal.
- **Hard Route (`explain_bug`) → `groq/openai/gpt-oss-120b`:** Explaining subtle Python bugs (mutable default arguments, list mutation during iteration, operator precedence, unguarded division/key lookups) and generating concise fixes benefits from stronger reasoning capacity.
- **Fallback Policy (`FALLBACK_MODEL = groq/openai/gpt-oss-20b`):** If a primary model call raises an exception (such as `NotFoundError`, `RateLimitError`, or timeout), `call_model()` catches the failure at the gateway choke point, logs the fallback event, and retries once against the fallback model while preventing infinite retry loops via `_is_fallback`.

## 2. Benchmark Results (20 Requests + Fallback Verification)

| Route | Task | Target Model | Requests ($n$) | Avg Latency | Avg Cost / Req | Total Cost |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: |
| `easy` | Sentiment classification | `groq/openai/gpt-oss-20b` | 10 | 0.54s | $0.000036 | $0.000364 |
| `hard` | Python bug explanation & fix | `groq/openai/gpt-oss-120b` | 10 | 0.86s | $0.000231 | $0.002307 |
| **Combined** | **All benchmark traffic** | **Mixed (50% easy / 50% hard)** | **20** | **0.70s** | **$0.000134** | **$0.002671** |

### Cost & Latency Comparison
- **Latency savings:** Routing simple classification tasks to `gpt-oss-20b` reduced average latency by **37.2%** compared to `gpt-oss-120b` (`0.54s` vs. `0.86s`).
- **Cost savings:** Each `easy` request cost **6.4x less** on average than a `hard` request (`$0.000036` vs. `$0.000231`). If all 20 requests had been routed indiscriminately to `gpt-oss-120b`, the estimated total cost would have been ~$0.004614 (`20 × $0.000231`), whereas tiered routing cost **$0.002671**—a **42.1% total cost reduction** on a 50/50 workload (and >75% savings in production workloads where 80–90% of traffic is simple classification/extraction).

## 3. Fallback & Operational Lessons
1. **Fallback Verification:** Calling `call_model("groq/non-existent-model-id", "Reply with one word: ok")` triggered `NotFoundError`, logged `[fallback] primary=groq/non-existent-model-id failed (NotFoundError); retrying with groq/openai/gpt-oss-20b`, and recovered cleanly in `1.70s` at `$0.000026`.
2. **Provider Resilience:** During initial testing against Google AI Studio, deprecated model IDs (`gemini-2.0-flash`) and free-tier daily quota limits (`429 RateLimitError`) blocked execution. Because all calls were isolated behind a single LiteLLM gateway function (`call_model`), switching providers and models required changing only the model constants and API key environment variable without touching business logic (`classify_sentiment` or `explain_bug`).
