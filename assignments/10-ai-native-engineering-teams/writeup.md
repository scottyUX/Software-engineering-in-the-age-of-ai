# Week 10 — AI-Native Teams: Gateway, Routing & Cost

**Experiment date:** 13 December 2026

## 1. Routing and fallback configuration

The application centralizes model generation through LiteLLM
in `call_model()`. The `route()` function selects a primary model
according to task difficulty.

| Task | Primary model | Fallback |
|---|---|---|
| Sentiment classification | ollama/qwen3:4b | ollama/llama3.1:8b |
| Bug explanation | gemini/gemini-3.8-flash | ollama/llama3.1:8b |

Configuration is environment-based. Credentials are stored in an
ignored local `.env` file, with a credential-free `.env.example`
provided for reproducibility.

Each provider attempt has a configured 120-second timeout.
Provider retries are disabled. The gateway permits at most one
fallback attempt and does not retry the same fallback model.
The timeout applies per attempt, not to the complete request.

Initial integration tests exposed an empty Qwen response and
unsupported Gemini parameters. A larger Qwen token budget and
minimal Gemini parameters resolved the compatibility problems
during subsequent provider tests.

## 2. Experimental method

The benchmark used ten sentiment inputs and ten Python bug inputs.
Ten additional Gemini sentiment requests reused the same sentiment
inputs to estimate the always-strong alternative.

Requests were executed sequentially. End-to-end latency was measured
with `time.perf_counter()`, including failed primary attempts and
fallback execution. The five-second pacing delays between requests
were excluded from request latency.

Sentiment labels were evaluated automatically. Bug explanations
were reviewed using three binary criteria: root cause, consequence,
and technically valid fix.

## 3. Results

| Route | Attempts | Responses | Fallbacks | Mean latency | Median latency | Recorded response cost (paid equivalent) |
|---|---:|---:|---:|---:|---:|---:|
| Routed sentiment | 10 | 10 | 0 | 2.012 s | 1.254 s | $0.00000000 |
| Routed bugs | 10 | 10 | 9 | 51.285 s | 44.141 s | $0.00325875 |
| Strong sentiment baseline | 10 | 8 | 0 | 57.313 s | 54.791 s | $0.00425325 |

The required routed workload returned 20/20 responses.
The additional baseline returned 8/10 responses.
Overall, 28/30 benchmark requests returned responses.

The local sentiment model classified all ten inputs correctly.
Gemini classified all eight returned sentiment responses correctly,
but two baseline requests failed.

Nine hard-task primary calls failed: eight service-unavailable
errors and one timeout. All nine recovered through the local
fallback. The baseline additionally encountered one timeout
and one rate-limit error.

Twelve automated regression tests passed, including simulated
timeout recovery and loop prevention. A live invalid-model test
also demonstrated successful fallback after a NotFoundError.

## 4. Quality assessment

| Case | Root cause | Consequence | Fix | Total | Review |
|---|---:|---:|---:|---:|---|
| B01 | 1 | 1 | 0 | 2/3 | statistics.mean raises StatisticsError on empty input. |
| B02 | 1 | 1 | 1 | 3/3 | Correct None-based fix; minor contradictory wording. |
| B03 | 1 | 0 | 1 | 2/3 | Final value is 2, not 3. |
| B04 | 1 | 0 | 1 | 2/3 | Removal skips elements; repeated processing claim is inaccurate. |
| B05 | 1 | 1 | 1 | 3/3 | Correct off-by-one diagnosis and fix. |
| B06 | 1 | 1 | 1 | 3/3 | Correct lost-update diagnosis and shared lock. |
| B07 | 1 | 1 | 1 | 3/3 | Correct diagnosis of swallowed errors. |
| B08 | 1 | 1 | 1 | 3/3 | Correct sorted() replacement. |
| B09 | 1 | 1 | 1 | 3/3 | Correct shallow-copy diagnosis and deepcopy fix. |
| B10 | 1 | 0 | 0 | 1/3 | Substring matching does not enforce exact admin identity. |

The strict manual assessment awarded 25/30 points.
Six of ten explanations received full marks.

Response availability is not equivalent to answer correctness.
In particular, the Gemini answer for B10 proposed substring
matching rather than the expected exact identity check.

The rubric was applied retrospectively to the recorded responses
against the expected findings defined in the benchmark dataset.
It is a small manual assessment, not an independent blinded review.

## 5. Cost analysis

Google's standard Gemini 3.8 Flash paid rates on the experiment
date were USD 0.75 per million input tokens and USD 3.75 per
million output tokens, including thinking tokens.

Source: https://ai.google.dev/gemini-api/docs/pricing

Pricing checked: 13 December 2026. The published rates change
on 1 January 2027.

Local inference has zero provider API fees. Hardware, electricity
and maintenance costs were not measured.

The experiment was designed for the Gemini free tier, where
eligible requests have zero token charges. Actual account
expenditure must be confirmed from the project's billing status;
the benchmark does not independently verify billing.

Paid-equivalent cost is calculated as:

    (input_tokens * 0.75 + completion_tokens * 3.75) / 1000000

Reasoning tokens are included in completion tokens and are not
counted twice.

The per-request cost evidence distinguishes recorded successful
response costs from unknown full costs. Failed hosted attempts
lack usage metadata, so their paid-equivalent costs cannot be
assumed to be zero.

### Projected savings versus always using the strong model

Mean Gemini sentiment cost, based on 8 successful
responses: USD 0.00053166 per request.

Gemini bug explanation cost, based on 1 successful
primary response: USD 0.00325875 per request.

For a hypothetical healthy-provider workload with ten easy
and ten hard requests:

| Policy | Projected API cost |
|---|---:|
| Always use Gemini | USD 0.03790406 |
| Route easy tasks locally | USD 0.03258750 |
| Projected savings | USD 0.00531656 |
| Relative savings | 14.03% |

This is an illustrative projection, not a measured complete
always-strong workload. The hard-task estimate is particularly
uncertain because only one hosted hard-task response succeeded.
Failed-attempt costs, infrastructure costs and future pricing
changes are excluded.

## 6. Recommended routing policy

Use the local Qwen model for straightforward sentiment
classification. Its observed accuracy was 10/10, with much
lower latency than the hosted sentiment baseline.

Reserve hosted models for tasks that genuinely require more
complex reasoning, subject to availability and quality checks.
Use a bounded local fallback when the hosted provider fails.

For production, add a circuit breaker to avoid repeatedly
waiting on an unavailable provider, rate-limit-aware scheduling,
and output validation. These are recommendations, not features
implemented in this submission.

Bug explanations should undergo human review or executable
verification before being used to modify production code.
The current experiment does not establish that Gemini is
consistently superior to the local fallback.

## 7. Limitations

- Small dataset and single sequential benchmark session.
- Different model-specific generation parameters.
- Possible model-loading and provider-load effects.
- Free-tier availability may differ from paid-tier availability.
- No independent measurement of failed hosted attempt costs.
- Only one successful hosted hard-task response.
- Manual, non-blinded bug quality assessment.
- No measurement of local hardware or electricity costs.

## 8. What I learned

Treating model calls as infrastructure makes routing, observability
and failure recovery shared application responsibilities rather
than concerns scattered throughout individual features.
The benchmark demonstrated that a small local model can be
sufficient for simple tasks while avoiding hosted API costs.
The frequent hosted failures showed why bounded fallback and
accurate failure logging are essential for availability.
Finally, model quality must be evaluated separately from response
success, latency and cost before adopting a production policy.

## 9. Reproducibility and evidence

- [Gateway implementation](starter/gateway_app.py)
- [Regression tests](starter/test_gateway.py)
- [Benchmark dataset and runner](starter/benchmark.py)
- [Analysis script](starter/analyze_results.py)
- [Raw benchmark results](starter/evidence/benchmark_results.jsonl)
- [Benchmark CSV](starter/evidence/benchmark_results.csv)
- [Benchmark console](starter/evidence/benchmark_console.txt)
- [Regression test output](starter/evidence/unit_tests.txt)
- [Initial live tests](starter/evidence/live_gateway_initial.txt)
- [Provider compatibility tests](starter/evidence/provider_compatibility.txt)
- [Quality assessment](starter/evidence/quality_review.csv)
- [Per-request cost analysis](starter/evidence/request_costs.csv)
- [Analysis summary](starter/evidence/analysis_summary.json)
