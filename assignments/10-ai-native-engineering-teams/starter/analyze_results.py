"""Analyze recorded benchmark evidence without calling any models."""

import csv
import json
import statistics
from collections import Counter
from pathlib import Path

OUT = Path("evidence")

rows = [
    json.loads(line)
    for line in (OUT / "benchmark_results.jsonl")
    .read_text(encoding="utf-8").splitlines()
    if line.strip()
]

assert len(rows) == 30
assert len({(r["group"], r["id"]) for r in rows}) == 30

INPUT_RATE = 0.75 / 1_000_000
OUTPUT_RATE = 3.75 / 1_000_000

quality = {
    "B01": (1, 1, 0, "statistics.mean raises StatisticsError on empty input."),
    "B02": (1, 1, 1, "Correct None-based fix; minor contradictory wording."),
    "B03": (1, 0, 1, "Final value is 2, not 3."),
    "B04": (1, 0, 1, "Removal skips elements; repeated processing claim is inaccurate."),
    "B05": (1, 1, 1, "Correct off-by-one diagnosis and fix."),
    "B06": (1, 1, 1, "Correct lost-update diagnosis and shared lock."),
    "B07": (1, 1, 1, "Correct diagnosis of swallowed errors."),
    "B08": (1, 1, 1, "Correct sorted() replacement."),
    "B09": (1, 1, 1, "Correct shallow-copy diagnosis and deepcopy fix."),
    "B10": (1, 0, 0, "Substring matching does not enforce exact admin identity."),
}


def observed_cost(row):
    """Cost of successful recorded response, excluding failed attempts."""
    if row["status"] != "success":
        return None

    if row["actual_model"].startswith("ollama/"):
        return 0.0

    if row["actual_model"] == "gemini/gemini-3.8-flash":
        if row.get("prompt_tokens") is None:
            return None
        if row.get("completion_tokens") is None:
            return None
        return (
            row["prompt_tokens"] * INPUT_RATE
            + row["completion_tokens"] * OUTPUT_RATE
        )

    return None


for row in rows:
    row["observed_paid_cost_usd"] = observed_cost(row)

    # Failed hosted attempts have unknown paid-tier token usage.
    row["full_paid_cost_usd"] = (
        None
        if row["status"] != "success"
        or (
            row.get("fallback_used")
            and row["requested_model"].startswith("gemini/")
        )
        else row["observed_paid_cost_usd"]
    )


groups = {
    "Routed sentiment": [
        r for r in rows
        if r["group"] == "routed" and r["task"] == "easy"
    ],
    "Routed bugs": [
        r for r in rows
        if r["group"] == "routed" and r["task"] == "hard"
    ],
    "Strong sentiment baseline": [
        r for r in rows if r["group"] == "baseline"
    ],
}

summary = {}

for name, group in groups.items():
    assert len(group) == 10
    success = [r for r in group if r["status"] == "success"]
    latency = [r["latency_seconds"] for r in group]

    summary[name] = {
        "attempted": len(group),
        "successful": len(success),
        "fallbacks": sum(bool(r.get("fallback_used")) for r in group),
        "mean_latency": statistics.mean(latency),
        "median_latency": statistics.median(latency),
        "min_latency": min(latency),
        "max_latency": max(latency),
        "successful_mean_latency": statistics.mean(
            r["latency_seconds"] for r in success
        ),
        "observed_paid_cost_usd": sum(
            r["observed_paid_cost_usd"]
            for r in success
            if r["observed_paid_cost_usd"] is not None
        ),
        "unknown_full_cost_requests": sum(
            r["full_paid_cost_usd"] is None for r in group
        ),
    }

baseline = [
    r for r in groups["Strong sentiment baseline"]
    if r["status"] == "success"
]

hard_cloud = [
    r for r in groups["Routed bugs"]
    if r.get("actual_model") == "gemini/gemini-3.8-flash"
]

easy_cost = statistics.mean(
    r["observed_paid_cost_usd"] for r in baseline
)

hard_cost = statistics.mean(
    r["observed_paid_cost_usd"] for r in hard_cloud
)

# Hypothetical healthy-provider workload, 50% easy / 50% hard.
always_strong = 10 * easy_cost + 10 * hard_cost
task_aware = 10 * hard_cost
savings = always_strong - task_aware
savings_pct = 100 * savings / always_strong

errors = Counter(
    r["primary_error"]
    for r in rows
    if r.get("primary_error")
)

for row in rows:
    if row["status"] == "failed":
        errors[row["error"].split("last error: ")[-1]] += 1

quality_score = sum(sum(v[:3]) for v in quality.values())

assert quality_score == 25

with (OUT / "quality_review.csv").open(
    "w", encoding="utf-8", newline=""
) as f:
    writer = csv.writer(f)
    writer.writerow([
        "id", "root_cause", "consequence", "fix",
        "score", "review_notes"
    ])
    for case, values in quality.items():
        writer.writerow([
            case, *values[:3], sum(values[:3]), values[3]
        ])

with (OUT / "request_costs.csv").open(
    "w", encoding="utf-8", newline=""
) as f:
    fields = [
        "id", "group", "task", "status",
        "requested_model", "actual_model",
        "prompt_tokens", "completion_tokens",
        "reasoning_tokens", "fallback_used",
        "observed_paid_cost_usd", "full_paid_cost_usd"
    ]
    writer = csv.DictWriter(
        f, fieldnames=fields, extrasaction="ignore"
    )
    writer.writeheader()
    writer.writerows(rows)

analysis = {
    "groups": summary,
    "errors": dict(errors),
    "bug_quality_score": quality_score,
    "bug_quality_max": 30,
    "projection": {
        "easy_cloud_cost_per_request": easy_cost,
        "hard_cloud_cost_per_request": hard_cost,
        "easy_sample_size": len(baseline),
        "hard_sample_size": len(hard_cloud),
        "always_strong_20_requests_usd": always_strong,
        "task_aware_20_requests_usd": task_aware,
        "projected_savings_usd": savings,
        "projected_savings_percent": savings_pct,
    }
}

(OUT / "analysis_summary.json").write_text(
    json.dumps(analysis, indent=2), encoding="utf-8"
)

table = [
    "| Route | Attempts | Responses | Fallbacks | Mean latency | Median latency | Recorded response cost (paid equivalent) |",
    "|---|---:|---:|---:|---:|---:|---:|"
]

for name, data in summary.items():
    table.append(
        f"| {name} | {data['attempted']} | "
        f"{data['successful']} | {data['fallbacks']} | "
        f"{data['mean_latency']:.3f} s | "
        f"{data['median_latency']:.3f} s | "
        f"${data['observed_paid_cost_usd']:.8f} |"
    )

quality_table = [
    "| Case | Root cause | Consequence | Fix | Total | Review |",
    "|---|---:|---:|---:|---:|---|"
]

for case, v in quality.items():
    quality_table.append(
        f"| {case} | {v[0]} | {v[1]} | {v[2]} | "
        f"{sum(v[:3])}/3 | {v[3]} |"
    )

report = f"""# Week 10 — AI-Native Teams: Gateway, Routing & Cost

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

{chr(10).join(table)}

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

{chr(10).join(quality_table)}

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

Mean Gemini sentiment cost, based on {len(baseline)} successful
responses: USD {easy_cost:.8f} per request.

Gemini bug explanation cost, based on {len(hard_cloud)} successful
primary response: USD {hard_cost:.8f} per request.

For a hypothetical healthy-provider workload with ten easy
and ten hard requests:

| Policy | Projected API cost |
|---|---:|
| Always use Gemini | USD {always_strong:.8f} |
| Route easy tasks locally | USD {task_aware:.8f} |
| Projected savings | USD {savings:.8f} |
| Relative savings | {savings_pct:.2f}% |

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
"""

Path("../writeup.md").write_text(report, encoding="utf-8")

print(json.dumps(analysis, indent=2))
print("\nQuality assessment:", quality_score, "/ 30")
print("Writeup generated: ../writeup.md")
