# Week 10 — AI-Native Teams: Gateway, Routing & Cost

Student: Gizem Sel

## 1. Overview

I finished the starter gateway (`gateway_app.py`) so that both tasks go through one LiteLLM
choke point. The easy task (sentiment) goes to a small model, the hard task (bug
explanation) goes to a stronger model, and a primary error or timeout falls back once to a
third model. I ran 20 real routed requests (10 per task) plus an "always use the strong
model" baseline, and recorded latency, tokens, API cost and output quality for every
request.

All models run locally through Ollama on an Apple M2 MacBook (16 GB RAM). No API key was
used and **every measured API cost is $0**. A measured dollar saving therefore does not
exist; Section 9 adds a clearly labelled **hypothetical** cloud re-pricing of the measured
token counts.

The work went through two iterations, and both are kept:
- **v1** used `llama3.2:1b` as the small model. Its sentiment accuracy was 6/10 and it got
  0/3 neutral inputs right, which is not acceptable quality (results archived in
  `results/v1_llama3.2-1b/`).
- **v2 (final)** uses `llama3.2:3b`. It was chosen on a separate dev set, without changing
  the benchmark inputs or the prompt, and reaches **9/10 = 90%**, our own quality target.

Headline results of the final (v2) run:
- 20/20 routed requests succeeded, each on the model its route intended, with 0 fallbacks.
- Sentiment on `llama3.2:3b`: avg **0.220 s**, against **0.465 s** on the strong model
  (2.1× faster). Accuracy was **9/10** on the small model and 8/10 on the strong one
  (strict scoring).
- Bug explanation on `llama3.1:8b`: avg **19.3 s** (p95 27.3 s), 86% of rubric points.
- A live, unmocked fallback check passed 6/6 scenarios, and 25/25 unit tests pass.

## 2. Gateway Architecture

```
classify_sentiment(review) ─┐                                     ┌─ litellm.completion(primary)  e.g. ollama/llama3.2:3b
                            ├─► route(task) ─► call_model(model) ─┤   (≤ 2 attempts, no recursion)
explain_bug(code) ──────────┘   select_model()                    └─ litellm.completion(FALLBACK_MODEL)  ollama/mistral
                                (rules + policy)                     └─► GatewayResult(text, model_used, fallback_used,
                                                                          latency_s, tokens, cost_usd, attempts)
```

- **`call_model(model, prompt)`** is the single choke point. Every model call goes through
  it, including the benchmark, the baseline, the probe, model selection and the live
  fallback checks. It does the following:
  - calls `litellm.completion`;
  - measures latency with `time.perf_counter()`, which is monotonic;
  - reads token usage from the response and computes the cost;
  - returns a `GatewayResult`.
- **`select_model(task, policy)` / `route(task, prompt)`** hold the routing rules. They log
  one line per request with the model used, the model requested, the fallback flag,
  latency, tokens and cost.
- **`compute_cost_usd()`** works as follows:
  - `ollama/*` costs $0 ("local, no API fee").
  - Hosted models are priced from an explicit `PRICE_PER_MTOK` table or LiteLLM's price
    map.
  - If the provider returns no token usage, the cost is recorded as unknown and is never
    invented.
- No web UI, proxy server or extra services were added. The gateway is the in-process
  LiteLLM SDK, as in the starter.

## 3. Model Configuration and Routing Rules

| Role | Model (LiteLLM id) | Parameters / quantization | Disk | Why |
| --- | --- | --- | --- | --- |
| `EASY_MODEL` | `ollama/llama3.2:3b` | 3.2B, Q4_K_M | 2.0 GB | best quality/latency balance on the dev set (Section 8) |
| `HARD_MODEL` | `ollama/llama3.1:8b` | 8.0B, Q4_K_M | 4.9 GB | strongest local model; best bug explanations |
| `FALLBACK_MODEL` | `ollama/mistral:latest` | 7.2B, Q4_K_M | 4.4 GB | different model family, so one broken model or runtime does not take down both |

The v1 small model, `ollama/llama3.2:1b` (1.2B, Q8_0, 1.3 GB), was replaced. All models are
free downloads and run on an M2 with 16 GB RAM.

Every setting comes from an environment variable with a local default. `.env.example`
holds placeholders only.

| Variable | Default |
| --- | --- |
| `EASY_MODEL` | `ollama/llama3.2:3b` |
| `HARD_MODEL` | `ollama/llama3.1:8b` |
| `FALLBACK_MODEL` | `ollama/mistral:latest` |
| `GATEWAY_TIMEOUT_S` | 180 |
| `GATEWAY_FALLBACK_TIMEOUT_S` | 180 |
| `GATEWAY_TEMPERATURE` | 0 |
| `SENTIMENT_PROMPT_VERSION` | `v1_starter` |

A hosted model can be used by setting, for example, `HARD_MODEL=gpt-4o-mini` and exporting
`OPENAI_API_KEY` in the shell. LiteLLM reads the key from the environment, so the key never
appears in code, logs or the repository. `.env` is git-ignored.

Routing rules (`TASK_TIERS`):

| Task name(s) | Tier | `task_aware` policy | `always_strong` policy (baseline) |
| --- | --- | --- | --- |
| `easy`, `sentiment` | easy | `EASY_MODEL` | `HARD_MODEL` |
| `hard`, `bug-explanation` | hard | `HARD_MODEL` | `HARD_MODEL` |
| anything else | – | `ValueError("Unsupported task …")`, no model call | same |

The sentiment prompt is the starter's prompt (`v1_starter`), unchanged. A prompt with
defined labels (`v2_defined`) was tested and rejected; see Section 8.

The 180 s timeout comes from the slowest observed run. Under memory pressure in v1, the 8B
model produced only 5.1–5.5 tokens/s and needed up to 90 s per answer. A 60 s timeout
would have turned normal slow answers into fallbacks.

## 4. Fallback Strategy

`call_model()` builds a fixed plan of at most two attempts, `[primary, FALLBACK_MODEL]`,
and walks through it in a loop:

- If the primary succeeds, the result is returned at once and the fallback is never called.
- Any exception from the primary triggers exactly one fallback call. `litellm.Timeout` and
  `TimeoutError` are labelled `timeout`; other errors are labelled with their class name.
- If primary == fallback, the fallback is dropped from the plan. Retrying the same broken
  model is not a fallback, and this rules out loops.
- If all attempts fail, `call_model()` raises `GatewayError("All models failed: …")`
  together with the attempt list.
- There is no recursion, and `num_retries=0` turns off LiteLLM's internal retries, so the
  call count can never exceed 2.
- The result records `requested_model`, `model_used` and `fallback_used`, plus a log per
  attempt: model, ok, error type, latency and redacted error text.
- `redact()` masks the following and caps the text at 200 characters:
  - `sk-…` keys;
  - `Bearer` tokens;
  - `api_key=` and `token=` values;
  - the value of any environment variable whose name contains KEY, TOKEN or SECRET.

## 5. Testing and Verification

**Unit/regression tests.** `python -m pytest -v test_gateway.py` runs the tests with
`litellm.completion` replaced by a fake. Result: **25 passed** (`results/pytest_output.txt`).

| # | Requirement | Test(s) |
| --- | --- | --- |
| 1 | easy → `EASY_MODEL` | `test_easy_task_routes_to_easy_model` |
| 2 | hard → `HARD_MODEL` | `test_hard_task_routes_to_hard_model`, `test_task_aliases_and_always_strong_policy` |
| 3 | primary OK → no fallback | `test_no_fallback_when_primary_succeeds` |
| 4 | primary error → fallback | `test_fallback_on_primary_error` |
| 5 | timeout → fallback | `test_fallback_on_timeout`, `test_builtin_timeout_error_is_classified_as_timeout` |
| 6 | primary == fallback → no loop | `test_same_primary_and_fallback_does_not_loop`, `test_no_internal_retries_requested` |
| 7 | both fail → controlled error | `test_both_models_fail_raises_gateway_error` |
| 8 | invalid task | `test_unsupported_task_is_rejected` (no model is called) |
| 9 | latency/cost logic | `test_latency_uses_monotonic_clock_and_is_reported`, `test_hosted_model_cost_uses_token_counts`, `test_missing_token_usage_is_not_invented`, `test_unknown_hosted_model_cost_is_unknown`, `test_summary_statistics`, `test_percentile_nearest_rank`, `test_savings_formula_and_zero_baseline`, `test_build_summary_comparison_with_paid_costs` |
| 10 | local cost = $0 | `test_local_model_cost_is_zero` |
| – | config via env, prompt version, no leaked secrets | `test_models_are_configurable_via_env`, `test_sentiment_prompt_version_is_configurable`, `test_errors_do_not_leak_secrets` |

**Live fallback verification.** `fallback_check.py` runs against real Ollama with no mocks.
Result: **6/6 passed** with the final configuration (`results/fallback_verification.json`).

| Scenario | What happened |
| --- | --- |
| primary OK | `llama3.2:3b` answered, 1 attempt, `fallback_used=False` |
| primary error (model not installed) | `NotFoundError`, then `mistral` answered (`fallback_used=True`) |
| primary timeout (`timeout=0.05` on `llama3.1:8b`) | attempt 1 `error_type=timeout`, then `mistral` answered |
| primary == fallback, both missing | `GatewayError` after exactly 1 attempt |
| primary and fallback both missing | `GatewayError` after exactly 2 attempts |
| task `translate` | `ValueError`, no model call |

## 6. Benchmark Methodology

- **Script.** `benchmark.py` sends every request through `route()` or `call_model()`, with
  no mocks. The final run (v2) took place on 2026-12-13, 17:41–17:46 UTC. The v1 run
  (16:44–16:57 UTC) is archived.
- **Environment.**
  - Hardware and software: Apple M2, 16 GB RAM, macOS 15.7.7, Python 3.12.15, LiteLLM
    1.113.4, Ollama 0.22.1.
  - Settings: temperature 0, all models on the GPU (`ollama ps`).
  - Memory: free memory was ~12–33% during v1 and ~28–79% around v2. This matters a lot
    for speed: the 8B model ran at 5.1–5.5 tokens/s in v1 and 16.0–18.0 tokens/s in v2.
    **Latencies are only compared within one run.**
- **Inputs (identical in v1 and v2).**
  - Sentiment: 10 different reviews with labels fixed in advance (4 positive, 3 negative,
    3 neutral).
  - Bug explanation: 10 different Python snippets with one intended bug each, covering
    empty-list division, an off-by-one index, a mutable default argument, `=` vs `==`, a
    `range` bound, an unclosed file, mutating a list while iterating, `+` vs `*`, a wrong
    not-found return and a missing recursion base case.
  - Prompts are the starter prompts.
- **Phases.** Each phase is recorded separately in `results/benchmark_runs.json` / `.csv`:
  1. `warmup` (W01–W02): one call per model, so that cold loading does not skew the stats.
     These calls stay in the file but are excluded from the route stats.
  2. `routed` (R01–R20): **the 20 required runs**, using task-aware routing.
  3. `baseline` (A01–A10): the same 10 sentiment inputs with policy `always_strong`.
  4. `probe` (P01–P10): the same 10 bug inputs sent to `EASY_MODEL`, to check an "always
     cheap" policy.
- **Fields per request.**
  - Identification: run id, phase, task, input.
  - Routing: selected model, model actually used, fallback flag, attempts.
  - Measurements: latency, input and output tokens (from Ollama usage), cost (USD) and its
    source.
  - Outcome: success, error, full output.
- **Cost.** Local Ollama calls cost $0 in API fees. This **excludes** electricity, hardware
  and operating effort.
- **Stats.**
  - Reported: mean, median, nearest-rank p95 (with n=10 this equals the maximum), min, max
    and total.
  - Only successful requests are included; failures are counted separately (there were
    none).
  - `python benchmark.py --summarize-only results/benchmark_runs.json` recomputes
    `summary.json` byte-identically.
- **Retries.** None. Every request ran exactly once.

## 7. Results Table

Real measurements of the final 20 routed runs (`results/summary.json`):

| Route | Model used | Requests | OK | Failed | Fallbacks | Avg latency | Median | p95 | Input / output tokens | Avg cost / request | Total cost |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| sentiment → easy | `ollama/llama3.2:3b` | 10 | 10 | 0 | 0 | **0.220 s** | 0.221 s | 0.255 s | 514 / 24 | **$0.00** | $0.00 |
| bug-explanation → hard | `ollama/llama3.1:8b` | 10 | 10 | 0 | 0 | **19.276 s** | 18.418 s | 27.337 s | 466 / 3,347 | **$0.00** | $0.00 |
| all 20 routed | both | 20 | 20 | 0 | 0 | 9.748 s | 5.670 s | 27.329 s | 980 / 3,371 | $0.00 | **$0.00** |

Bug-explanation latency ranged from 11.1 s to 27.3 s and followed answer length; the 8B
model produced 16.0–18.0 tokens/s.

Quality (details in `results/quality_review.md`):

| Route | Quality |
| --- | --- |
| sentiment on `llama3.2:3b` | **9/10 (90%)** strict and lenient; neutral 2/3 |
| bug explanation on `llama3.1:8b` | 34.5/40 rubric points (86%); bug identified **and** fixed in 8/10 |

**v1 vs v2.** Same inputs and prompts; only `EASY_MODEL` changed:

| Metric | v1: `llama3.2:1b` | v2: `llama3.2:3b` |
| --- | --- | --- |
| Sentiment accuracy, strict / lenient | 6/10 / 7/10 | **9/10 / 9/10** |
| Neutral inputs correct | 0/3 | 2/3 |
| Dev-set accuracy (24 held-out sentences) | 16/24 (66.7%) | 22/24 (91.7%) |
| Sentiment avg latency (routed) | 0.242 s | 0.220 s |
| Speed-up vs. 8B *in the same run* | 4.1× (0.242 vs 0.996 s) | 2.1× (0.220 vs 0.465 s) |
| Hard-task probe quality (if routed to the small model) | 19/40 (48%), 3/10 fixed | 29.5/40 (74%), 6/10 fixed |
| Loaded memory (`ollama ps`) | 1.7 GB | 2.5 GB |
| API cost | $0 | $0 |

The absolute latencies of v1 and v2 should not be compared with each other, because memory
pressure differed. Within the dev-set run, which used one session for all models, the 3B
model averaged 0.238 s against 0.155 s for the 1B model.

## 8. Always-Strong Baseline Comparison

The baseline sends every request to `HARD_MODEL`. Its sentiment half was measured for real
(A01–A10, same run as the routed requests). Its bug half is identical to the routed hard
runs (same model, same prompts), so those 10 measurements are reused rather than run twice.

| Metric (final v2 run) | Task-aware routing | Always strong | Difference |
| --- | --- | --- | --- |
| Total API cost (20 requests) | $0.00 | $0.00 | $0.00 |
| Cost savings (%) | – | – | **undefined:** the baseline cost is $0, so the formula divides by zero |
| Sentiment avg latency | 0.220 s | 0.465 s | −0.245 s (**2.1× faster**) |
| Sentiment median / p95 | 0.221 / 0.255 s | 0.453 / 0.507 s | |
| Sentiment total (10 requests) | 2.20 s | 4.65 s | −2.45 s |
| End-to-end, all 20 requests | 194.96 s | 197.41 s | −2.45 s (−1.2%) |
| Sentiment accuracy, strict | **9/10** | 8/10 | +1 (the 8B model twice ignored the one-word format) |
| Sentiment accuracy, lenient | 9/10 | 10/10 | −1 (S06 neutral missed) |
| Memory of the loaded sentiment model | 2.5 GB | 5.2 GB | 2.7 GB less |

**Reading.**
- Routing saved **no money** in this all-local setup, because both strategies have $0 API
  cost.
- It halved sentiment latency and used about half the memory.
- Quality on the easy task stayed at the 90% bar: one input better than the strong model
  on strict scoring, one input worse on lenient scoring.
- Over the whole 20-request workload the latency gain is only 1.2%, because the hard task
  takes 98.9% of the time.

**How the small model was chosen.** Details are in `results/quality_review.md` and
`results/sentiment_selection.json`.
- The first attempt was a better prompt (`v2_defined`, which defines each label). It
  backfired: the 1B model answered "neutral" for all 24 dev sentences (8/24), and the 8B
  model fell from 21/24 to 16/24 because it started replying with emotion words.
- `llama3.2:3b` with the unchanged starter prompt scored 22/24 (91.7%) on the held-out dev
  set and was selected. Its 23/24 with `v2_defined` was not worth a prompt that is fragile
  across models and would make the baseline unfair.
- The benchmark inputs were not used for this choice and were not changed.

**Hypothetical cloud comparison (not measured).** Results are in
`results/hypothetical_costs.json`.
- Method: the measured v2 token counts are re-priced at OpenAI's published standard
  prices.
- Prices, per 1M tokens: gpt-4o-mini at $0.15 input / $0.60 output; gpt-4o at $2.50 /
  $10.00.
- Source: https://developers.openai.com/api/docs/pricing (the redirect target of
  platform.openai.com/docs/pricing), fetched 2026-12-13. These prices are identical to
  LiteLLM 1.113.4's price map.
- Formulas:
  - request cost = (input tokens × input price + output tokens × output price) / 1,000,000
  - savings % = (baseline − routing) / baseline × 100

| Hypothetical scenario | Routing (20 req) | Always strong (20 req) | Savings | Savings on the sentiment route only |
| --- | --- | --- | --- | --- |
| A: easy = local `llama3.2:3b` ($0), hard = gpt-4o-mini | $0.002078 | $0.002152 | $0.000074 (**3.4%**) | 100% |
| B: easy = gpt-4o-mini, hard = gpt-4o | $0.034727 | $0.035865 | $0.001139 (**3.2%**) | 92.6% |

Caveat: Llama tokenizers count differently from OpenAI's, and hosted models would write
answers of a different length. The table shows the shape of the saving, not an exact bill.

## 9. Recommended Routing Policy and Projected Savings

1. **Cheap tier (`EASY_MODEL` = `llama3.2:3b`)** handles short, closed-output tasks:
   classification, extraction, yes/no. A task is admitted to this tier only after a
   labelled eval meets the agreed bar (here ≥ 90%). Sentiment meets it: 90% on the
   benchmark and 91.7% on the held-out dev set. The 1B model (60%) did not, and was
   rejected.
2. **Strong tier (`HARD_MODEL` = `llama3.1:8b`)** handles open-ended reasoning: bug
   explanation, code review, multi-step answers. The probe supports this: the 3B model was
   1.7× faster on bug explanation (11.2 s vs 19.3 s) but reached 74% of rubric points
   against 86%, fixed only 6/10 bugs against 8/10, and kept the bug entirely in B08.
3. **Fallback** covers availability only: timeouts, provider errors and a missing model.
   It goes to a different model family and makes at most one extra call. It is not a
   quality mechanism.
4. **When quality falls short:**
   - Re-run the labelled eval whenever a model or prompt changes.
   - Demote a task to the strong tier, or try a larger cheap model, if accuracy falls
     below the bar. That is what happened here with 1B → 3B.
   - Validate closed-label outputs and escalate invalid ones to the strong tier. This is a
     recommendation; it is **not implemented or measured**.
   - Keep a held-out set, so that prompt changes are not tuned on the evaluation data.
5. **Cost vs latency.** The cheap tier gives the biggest latency win on short tasks (2.1×
   here). It gives the biggest dollar win when it is local, or much cheaper than the
   strong tier, **and easy requests dominate the traffic**.

Projected savings against "always strong", using the measured v2 tokens per request and
the hypothetical prices above. **These are projections, not measurements:**

| Traffic mix | Scenario A (local 3B + gpt-4o-mini) | Scenario B (gpt-4o-mini + gpt-4o) |
| --- | --- | --- |
| 50% easy / 50% hard (this benchmark) | 3.4% | 3.2% |
| 80% easy / 20% hard | 12.4% | 11.5% |
| 95% easy / 5% hard | 40.3% | 37.3% |

What this means for this project:
- **Real API saving: $0**, because both strategies are free locally.
- **Projected saving with a paid strong model: about 3–40%**, depending on the share of
  easy traffic.
- Quality on the easy route held at the 90% bar (9/10, against 8/10 strict for the strong
  model), and the hard route stays on the strong model.

## 10. Limitations

- **Cost.** All real costs are $0 because every model is local. Savings against "always
  strong" can therefore only be shown hypothetically, and that estimate uses Llama token
  counts with OpenAI prices.
- **Sample size.** There is one run per input and 10 inputs per task. The 90% result is
  9/10, so a single input decides whether the target is met; the dev set (22/24) is
  supporting evidence. With n=10, p95 equals the maximum.
- **Latency noise.** Latency depends heavily on memory pressure: the 8B model was about 3×
  faster in v2 than in v1. Absolute numbers are specific to this laptop at that moment.
- **Baseline.** The hard half of the baseline reuses the routed hard measurements.
- **Quality review.**
  - Sentiment labels and the dev set were written by me and my assistant.
  - The bug rubric was scored by a single reviewer (the AI assistant that built the
    gateway), without blinding, and should be spot-checked.
  - The automatic keyword check overestimates quality.
  - At temperature 0, three 8B answers still differed between v1 and v2 (GPU
    non-determinism) and were re-scored.
  - Input B07 prints the intended result for its specific list, so that bug is latent.
- **Fallback.** The live timeout test forces a 0.05 s timeout. No natural error or timeout
  happened in either benchmark run.
- **Scope.** There is no streaming, caching, rate limiting, budget cap or metrics store.
  Output validation with escalation is only recommended.

## 11. What I Learned

Routing every model call through one `call_model()` choke point turned model choice,
fallback and cost/latency logging into configuration that the whole team can change in one
place without touching task code. Treating "cheap model for easy tasks" as a hypothesis
paid off: the 1B model looked fine until a labelled eval showed it missed every neutral
review, and swapping to a 3B model chosen on a held-out set restored 90% accuracy at half
the strong model's latency. Fallback is availability engineering rather than a quality
fix, so it needs a hard cap on attempts and tests against real failures such as a missing
model or a forced timeout. Because routing rules, prices, quality bars and secrets are
shared policy, an AI-native team should run the gateway as central, versioned
infrastructure with per-route metrics, so that cost and quality trade-offs are decided from
data instead of guessed feature by feature.
