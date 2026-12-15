# Week 10 Writeup - AI-Native Teams: Gateway, Routing & Cost

**Student:** Zuhal Çolak  
**Repository:** https://github.com/zuhalcolak/week10-llm-gateway  
**Date:** December 2026  

---

## 1. Routing & Fallback Configuration

All LLM calls flow through a single gateway choke point in `gateway_app.py` (`call_model_with_metadata` / `call_model`) powered by **LiteLLM**. Every model identifier and optional provider API key is injected through environment variables (documented in `.env.example`; zero secrets committed).

### Configured Models & Rules

| Route / Role | Env Var | Default Model | Local Cost | Hosted-Tier Reference Rate (per 1M tokens) |
|---|---|---|---|---|
| **Easy task** (`classify_sentiment`) | `EASY_MODEL` | `ollama/qwen2.5:0.5b` | `$0.00` | `$0.15` in / `$0.60` out (`gpt-4o-mini` tier) |
| **Hard task** (`explain_bug`) | `HARD_MODEL` | `ollama/qwen2.5:3b` | `$0.00` | `$2.50` in / `$10.00` out (`gpt-4o` tier) |
| **Fallback** (error / timeout) | `FALLBACK_MODEL` | `ollama/qwen2.5:1.5b` | `$0.00` | `$0.40` in / `$1.60` out (`gpt-4.1-mini` tier) |

### Routing & Loop-Guard Rules
1. **Task-aware dispatch (`route` / `route_with_metadata`):** `"easy"` routes to `EASY_MODEL`; `"hard"` routes to `HARD_MODEL`; any unknown task label fails fast with `ValueError`.
2. **Single-hop fallback with loop guard (`call_model_with_metadata`):** The gateway tracks an `attempted: set[str]` set per request. If the primary model raises any provider error or exceeds `GATEWAY_TIMEOUT_SECONDS` (default `60s`), the gateway logs the failure reason and retries **once** against `FALLBACK_MODEL`, only if `FALLBACK_MODEL` is non-empty and not already in `attempted`. Using a distinct third model (`ollama/qwen2.5:1.5b`) ensures both `easy` and `hard` routes can fall back safely within the same process without ever looping.
3. **Verification:** Verified both in offline unit tests (`test_gateway.py`, 8/8 passed - covering primary error, timeout, `primary == fallback` loop guard, and double failure) and via a live fallback probe (`FB01`), where requesting `ollama/nonexistent-primary-model` raised `NotFoundError` and automatically recovered on `ollama/qwen2.5:1.5b` in `0.222s` (`used_fallback=True`, output: `'positive'`).

---

## 2. Benchmark Results (20 Routed Runs + Baseline Comparison)

All 20 inputs (10 sentiment classification reviews + 10 Python bug snippets) were executed live through LiteLLM against local Ollama (`measure.py`) after warming each model once. To avoid proxy assumptions in the "always use the strong model" comparison, the 10 easy inputs were also measured directly on `HARD_MODEL` (`ollama/qwen2.5:3b`). Raw logs are saved in [`results/runs.json`](results/runs.json) and [`results/runs.csv`](results/runs.csv).

### Aggregate Route Summary

| Route | Runs | Quality Pass | Avg Latency (s) | Median (s) | P95 (s) | Avg Tokens (in + out) | Actual Cost / Req (Local) | Hosted-Tier Eq. Cost / Req |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Easy routed** (`ollama/qwen2.5:0.5b`) | 10 | 9/10 (90%) | 0.061 | 0.036 | 0.225 | 67.9 + 2.0 | `$0.000000` | `$0.000011` |
| **Hard routed** (`ollama/qwen2.5:3b`) | 10 | 10/10 (100%) | 5.141 | 4.847 | 7.315 | 85.2 + 153.4 | `$0.000000` | `$0.001747` |
| **Easy on Strong baseline** (`ollama/qwen2.5:3b`) | 10 | 10/10 (100%) | 0.192 | 0.163 | 0.397 | 67.9 + 2.0 | `$0.000000` | `$0.000190` |
| **Live fallback probe** (`nonexistent -> qwen2.5:1.5b`) | 1 | 1/1 (100%) | 0.222 | 0.222 | 0.222 | 50.0 + 2.0 | `$0.000000` | `$0.000023` |

### Per-Request Measurements (All 20 Routed Runs)

| Case | Route | Model Used | Latency (s) | Tokens (in+out) | Actual Cost | Hosted Eq. Cost | Quality |
|---|---|---|---:|---:|---:|---:|---|
| E01 | easy | `ollama/qwen2.5:0.5b` | 0.099 | 67 + 2 | `$0.000000` | `$0.000011` | PASS (`positive`) |
| E02 | easy | `ollama/qwen2.5:0.5b` | 0.036 | 69 + 2 | `$0.000000` | `$0.000012` | PASS (`negative`) |
| E03 | easy | `ollama/qwen2.5:0.5b` | 0.035 | 67 + 2 | `$0.000000` | `$0.000011` | PASS (`neutral`) |
| E04 | easy | `ollama/qwen2.5:0.5b` | 0.034 | 68 + 2 | `$0.000000` | `$0.000011` | PASS (`positive`) |
| E05 | easy | `ollama/qwen2.5:0.5b` | 0.035 | 67 + 2 | `$0.000000` | `$0.000011` | PASS (`negative`) |
| E06 | easy | `ollama/qwen2.5:0.5b` | 0.035 | 73 + 2 | `$0.000000` | `$0.000012` | PASS (`neutral`) |
| E07 | easy | `ollama/qwen2.5:0.5b` | 0.037 | 68 + 2 | `$0.000000` | `$0.000011` | MISS (`neutral` vs `positive`) |
| E08 | easy | `ollama/qwen2.5:0.5b` | 0.038 | 67 + 2 | `$0.000000` | `$0.000011` | PASS (`negative`) |
| E09 | easy | `ollama/qwen2.5:0.5b` | 0.036 | 67 + 2 | `$0.000000` | `$0.000011` | PASS (`neutral`) |
| E10 | easy | `ollama/qwen2.5:0.5b` | 0.225 | 66 + 2 | `$0.000000` | `$0.000011` | PASS (`positive`) |
| H01 | hard | `ollama/qwen2.5:3b` | 4.357 | 73 + 130 | `$0.000000` | `$0.001483` | PASS (ZeroDivisionError) |
| H02 | hard | `ollama/qwen2.5:3b` | 7.315 | 77 + 225 | `$0.000000` | `$0.002443` | PASS (Mutable default arg) |
| H03 | hard | `ollama/qwen2.5:3b` | 6.147 | 85 + 189 | `$0.000000` | `$0.002103` | PASS (Off-by-one IndexError) |
| H04 | hard | `ollama/qwen2.5:3b` | 5.337 | 94 + 160 | `$0.000000` | `$0.001835` | PASS (Late-binding closure) |
| H05 | hard | `ollama/qwen2.5:3b` | 5.767 | 91 + 174 | `$0.000000` | `$0.001968` | PASS (List mutation in loop) |
| H06 | hard | `ollama/qwen2.5:3b` | 4.182 | 87 + 124 | `$0.000000` | `$0.001458` | PASS (SQL injection) |
| H07 | hard | `ollama/qwen2.5:3b` | 4.508 | 89 + 134 | `$0.000000` | `$0.001563` | PASS (Shallow list copy) |
| H08 | hard | `ollama/qwen2.5:3b` | 5.170 | 89 + 153 | `$0.000000` | `$0.001753` | PASS (`is` vs `==`) |
| H09 | hard | `ollama/qwen2.5:3b` | 4.524 | 86 + 128 | `$0.000000` | `$0.001495` | PASS (Negative recursion) |
| H10 | hard | `ollama/qwen2.5:3b` | 4.104 | 81 + 117 | `$0.000000` | `$0.001373` | PASS (Float precision) |

*Quality note:* The single easy miss (`E07`: `"Setup took under two minutes and the battery easily lasts all week."`) was classified as `neutral` by `qwen2.5:0.5b` because praise was implied through factual metrics rather than explicit adjectives, while `qwen2.5:3b` scored 10/10.

---

## 3. Recommended Routing Policy & Projected Savings

### Recommended Policy
1. **Route short classification / extraction tasks (`easy`) to the small/local tier (`EASY_MODEL`):** Cuts easy-task latency by **68.2%** (`0.061s` vs `0.192s` avg) and reduces per-request easy cost by **94%** in hosted pricing (`$0.000011` vs `$0.000190`) or **100%** (`$0`) when self-hosted on Ollama. If a product needs >95% recall on subtle implicit-sentiment cases like `E07`, escalate only `"neutral"` outputs to `FALLBACK_MODEL` (`qwen2.5:1.5b`) as a cheap second opinion.
2. **Route code analysis and multi-step reasoning (`hard`) directly to `HARD_MODEL`:** Keeps bug-explanation quality at **10/10** where small models frequently hallucinate fixes.
3. **Keep a distinct mid-tier `FALLBACK_MODEL` behind a strict 1-hop loop guard:** Protects availability on provider 5xx/timeouts with bounded tail latency (`0.222s` observed in `FB01`) and zero retry storms.

### Projected Savings vs. "Always Use the Strong Model"

| Traffic Profile | Always Strong (Hosted Eq.) | Task-Routed (Hosted Small + Strong) | Hybrid (Local `$0` Easy + Hosted Strong) | Savings vs. Always Strong |
|---|---:|---:|---:|---|
| **Easy tasks only (per 10,000 reqs)** | `$1.90` | `$0.11` | `$0.00` | **94.0%** hosted / **100%** local |
| **50% Easy / 50% Hard (20-run benchmark)** | `$0.019368` | `$0.017584` | `$0.017470` | **9.2%** hosted / **9.8%** hybrid |
| **80% Easy / 20% Hard (per 10,000 reqs)** | `$5.01` | `$3.58` | `$3.49` | **28.6%** hosted / **30.3%** hybrid |

Notice how output token volume drives total cost: hard bug explanations averaged **153.4 completion tokens** vs. **2.0** for sentiment classification, so routing yields modest savings on a 50/50 split (**9.2%**) but substantial savings (**28.6%-30.3%**) plus a **68.2% easy-route speedup** on realistic production workloads where classification dominates request volume.

---

## 4. What I Learned

Treating model calls as team infrastructure behind a single LiteLLM gateway turns model selection, timeouts, fallbacks, and spend tracking into centralized configuration instead of scattered SDK calls. Measuring real requests revealed that routing is an empirical tradeoff rather than a free lunch: the 0.5B easy model ran 68.2% faster and cut easy-task equivalent cost by 94%, yet missed one subtle implicit-praise review (`E07`) that the stronger model caught. Putting a loop-guarded fallback in the choke point makes provider outages survivable without risking retry storms or runaway bills, and logging tokens and latency per route gives engineering teams the concrete data needed to evolve routing policies as models and pricing change.
