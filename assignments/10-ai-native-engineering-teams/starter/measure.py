"""Benchmark harness for Week 10: measures 10 easy + 10 hard routed requests,
an "always use strong model" baseline on the 10 easy inputs, and a live fallback probe.

Outputs:
  - results/runs.json     Full structured run log
  - results/runs.csv      Tabular per-request measurements
  - results/summary.md    Aggregated latency, accuracy, cost, and savings summary
"""

from __future__ import annotations

import csv
import json
import statistics
from pathlib import Path
from typing import Any

import gateway_app

RESULTS_DIR = Path(__file__).resolve().parent / "results"

EASY_CASES: list[dict[str, str]] = [
    {
        "id": "E01",
        "expected": "positive",
        "text": "This coffee grinder completely upgraded my mornings - quiet and consistent!",
    },
    {
        "id": "E02",
        "expected": "negative",
        "text": "Stopped charging after three days and support never replied to my ticket.",
    },
    {
        "id": "E03",
        "expected": "neutral",
        "text": "The package arrived on Tuesday in a standard brown cardboard box.",
    },
    {
        "id": "E04",
        "expected": "positive",
        "text": "Super lightweight laptop stand, sturdy aluminum build, worth every penny.",
    },
    {
        "id": "E05",
        "expected": "negative",
        "text": "Terrible audio quality with constant static and uncomfortable ear pads.",
    },
    {
        "id": "E06",
        "expected": "neutral",
        "text": "It has two USB-C ports and weighs 450 grams according to the manual.",
    },
    {
        "id": "E07",
        "expected": "positive",
        "text": "Setup took under two minutes and the battery easily lasts all week.",
    },
    {
        "id": "E08",
        "expected": "negative",
        "text": "Screen arrived scratched and the return portal threw an error twice.",
    },
    {
        "id": "E09",
        "expected": "neutral",
        "text": "I received the medium blue version that I ordered last Friday.",
    },
    {
        "id": "E10",
        "expected": "positive",
        "text": "Best mechanical keyboard I have owned - crisp tactile switches.",
    },
]

HARD_CASES: list[dict[str, Any]] = [
    {
        "id": "H01",
        "name": "ZeroDivisionError on empty list",
        "keywords": ["empty", "zero", "len"],
        "code": "def avg(xs):\n    return sum(xs) / len(xs)",
    },
    {
        "id": "H02",
        "name": "Mutable default argument",
        "keywords": ["mutable", "default", "none"],
        "code": "def add_item(item, items=[]):\n    items.append(item)\n    return items",
    },
    {
        "id": "H03",
        "name": "Off-by-one IndexError in loop",
        "keywords": ["index", "range", "out of range"],
        "code": "def last_diffs(nums):\n    return [nums[i+1] - nums[i] for i in range(len(nums))]",
    },
    {
        "id": "H04",
        "name": "Late-binding closure in loop",
        "keywords": ["closure", "late", "default", "bind", "2"],
        "code": "funcs = [lambda: i for i in range(3)]\nprint([f() for f in funcs])  # prints [2, 2, 2]",
    },
    {
        "id": "H05",
        "name": "Mutating list while iterating",
        "keywords": ["iterat", "modif", "skip", "remove", "comprehension"],
        "code": "def drop_evens(nums):\n    for n in nums:\n        if n % 2 == 0:\n            nums.remove(n)\n    return nums",
    },
    {
        "id": "H06",
        "name": "SQL injection via f-string",
        "keywords": ["sql injection", "parameter", "placeholder", "?"],
        "code": "def find_user(conn, name):\n    return conn.execute(f\"SELECT * FROM users WHERE name = '{name}'\").fetchall()",
    },
    {
        "id": "H07",
        "name": "Shallow copy shared inner list",
        "keywords": ["shallow", "shared", "reference", "copy", "same"],
        "code": "grid = [[0] * 3] * 3\ngrid[0][0] = 1  # mutates every row",
    },
    {
        "id": "H08",
        "name": "Identity vs equality comparison",
        "keywords": ["is", "==", "identity", "equality"],
        "code": "def is_big_match(a, b):\n    return (a + 1000) is (b + 1000)",
    },
    {
        "id": "H09",
        "name": "Missing recursion base case for negatives",
        "keywords": ["negative", "base case", "infinite", "recursion"],
        "code": "def fact(n):\n    if n == 0:\n        return 1\n    return n * fact(n - 1)",
    },
    {
        "id": "H10",
        "name": "Floating-point equality check",
        "keywords": ["float", "precision", "isclose", "round", "approx"],
        "code": "def check_total():\n    return 0.1 + 0.2 == 0.3",
    },
]


def _grade_easy(output: str, expected: str) -> bool:
    first_word = (
        output.strip().lower().split()[0].strip(".,!?:;\"'") if output.strip() else ""
    )
    return first_word == expected or expected in output.strip().lower()[:24]


def _grade_hard(output: str, keywords: list[str]) -> bool:
    lower = output.lower()
    return any(kw in lower for kw in keywords) and len(output.strip()) >= 40


def _stats(rows: list[dict[str, Any]]) -> dict[str, float | int]:
    latencies = [r["latency_s"] for r in rows]
    lat_sorted = sorted(latencies)
    p95_idx = max(0, min(len(lat_sorted) - 1, round(0.95 * (len(lat_sorted) - 1))))
    return {
        "count": len(rows),
        "passed": sum(1 for r in rows if r["quality_ok"]),
        "avg_latency_s": round(statistics.mean(latencies), 3),
        "median_latency_s": round(statistics.median(latencies), 3),
        "p95_latency_s": round(lat_sorted[p95_idx], 3),
        "avg_prompt_tokens": round(
            statistics.mean(r["prompt_tokens"] for r in rows), 1
        ),
        "avg_completion_tokens": round(
            statistics.mean(r["completion_tokens"] for r in rows), 1
        ),
        "total_actual_cost_usd": round(sum(r["actual_cost_usd"] for r in rows), 6),
        "avg_hosted_cost_usd": round(
            statistics.mean(r["hosted_equivalent_cost_usd"] for r in rows), 6
        ),
        "total_hosted_cost_usd": round(
            sum(r["hosted_equivalent_cost_usd"] for r in rows), 6
        ),
    }


def main() -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    # Warm up each model once so cold model-load time does not skew item #1
    print("Warming up models...")
    for m in dict.fromkeys(
        [gateway_app.EASY_MODEL, gateway_app.HARD_MODEL, gateway_app.FALLBACK_MODEL]
    ):
        gateway_app.call_model_with_metadata(
            m, "Say ok.", task="warmup", fallback_model=""
        )

    routed_rows: list[dict[str, Any]] = []
    baseline_easy_on_hard_rows: list[dict[str, Any]] = []

    print("\n--- Running 10 EASY routed inputs ---")
    for case in EASY_CASES:
        prompt = (
            "Classify the sentiment of the following review. "
            "Reply with exactly one lowercase word (positive, negative, or neutral): "
            f"{case['text']}"
        )
        res = gateway_app.route_with_metadata("easy", prompt)
        routed_rows.append(
            {
                "case_id": case["id"],
                "route_group": "easy_routed",
                "expected": case["expected"],
                "quality_ok": _grade_easy(res.content, case["expected"]),
                **res.to_dict(),
            }
        )

    print("\n--- Running 10 HARD routed inputs ---")
    for case in HARD_CASES:
        prompt = (
            "Explain the bug in this Python code concisely (2-4 sentences) "
            f"and show a corrected snippet:\n```python\n{case['code']}\n```"
        )
        res = gateway_app.route_with_metadata("hard", prompt)
        routed_rows.append(
            {
                "case_id": case["id"],
                "route_group": "hard_routed",
                "expected": case["name"],
                "quality_ok": _grade_hard(res.content, case["keywords"]),
                **res.to_dict(),
            }
        )

    print("\n--- Running 10 EASY inputs on HARD_MODEL (always-strong baseline) ---")
    for case in EASY_CASES:
        prompt = (
            "Classify the sentiment of the following review. "
            "Reply with exactly one lowercase word (positive, negative, or neutral): "
            f"{case['text']}"
        )
        res = gateway_app.call_model_with_metadata(
            gateway_app.HARD_MODEL, prompt, task="hard", fallback_model=""
        )
        print(
            f"[baseline-hard] {case['id']} model={res.model_used} "
            f"latency={res.latency_s:.2f}s tokens={res.prompt_tokens}+{res.completion_tokens}"
        )
        baseline_easy_on_hard_rows.append(
            {
                "case_id": case["id"],
                "route_group": "easy_on_hard_baseline",
                "expected": case["expected"],
                "quality_ok": _grade_easy(res.content, case["expected"]),
                **res.to_dict(),
            }
        )

    print(
        "\n--- Running live FALLBACK probe (unavailable primary -> FALLBACK_MODEL) ---"
    )
    fb_res = gateway_app.call_model_with_metadata(
        "ollama/nonexistent-primary-model",
        "Classify sentiment in one lowercase word (positive/negative/neutral): Great battery life!",
        task="easy",
        fallback_model=gateway_app.FALLBACK_MODEL,
    )
    fallback_probe = {
        "case_id": "FB01",
        "route_group": "fallback_probe",
        "expected": "positive",
        "quality_ok": _grade_easy(fb_res.content, "positive"),
        **fb_res.to_dict(),
    }
    print(
        f"[fallback-probe] requested={fb_res.requested_model} -> used={fb_res.model_used} "
        f"used_fallback={fb_res.used_fallback} latency={fb_res.latency_s:.2f}s "
        f"output={fb_res.content!r}"
    )

    easy_rows = [r for r in routed_rows if r["route_group"] == "easy_routed"]
    hard_rows = [r for r in routed_rows if r["route_group"] == "hard_routed"]

    easy_stats = _stats(easy_rows)
    hard_stats = _stats(hard_rows)
    baseline_easy_stats = _stats(baseline_easy_on_hard_rows)

    # Compare 20-request mixed workload (10 easy + 10 hard):
    # - Routed actual cost (local Ollama): $0.000000
    # - Routed hosted-equivalent cost: easy_stats + hard_stats
    # - Always-strong hosted-equivalent cost: baseline_easy_stats + hard_stats
    # - Also compute realistic production 80% easy / 20% hard mix (per 10,000 requests)
    routed_20_hosted = float(easy_stats["total_hosted_cost_usd"]) + float(
        hard_stats["total_hosted_cost_usd"]
    )
    always_strong_20_hosted = float(
        baseline_easy_stats["total_hosted_cost_usd"]
    ) + float(hard_stats["total_hosted_cost_usd"])
    savings_20_pct = (
        ((always_strong_20_hosted - routed_20_hosted) / always_strong_20_hosted) * 100
        if always_strong_20_hosted > 0
        else 0.0
    )

    # Local-easy + hosted-hard hybrid policy savings (easy=$0, hard=hosted)
    hybrid_20_cost = float(hard_stats["total_hosted_cost_usd"])
    hybrid_savings_20_pct = (
        ((always_strong_20_hosted - hybrid_20_cost) / always_strong_20_hosted) * 100
        if always_strong_20_hosted > 0
        else 0.0
    )

    # Latency speedup on easy tasks
    easy_latency_reduction_pct = (
        (
            (
                float(baseline_easy_stats["avg_latency_s"])
                - float(easy_stats["avg_latency_s"])
            )
            / float(baseline_easy_stats["avg_latency_s"])
        )
        * 100
        if float(baseline_easy_stats["avg_latency_s"]) > 0
        else 0.0
    )

    # 80/20 mix projection (8,000 easy + 2,000 hard)
    routed_80_20_hosted = 8000 * float(
        easy_stats["avg_hosted_cost_usd"]
    ) + 2000 * float(hard_stats["avg_hosted_cost_usd"])
    always_strong_80_20_hosted = 8000 * float(
        baseline_easy_stats["avg_hosted_cost_usd"]
    ) + 2000 * float(hard_stats["avg_hosted_cost_usd"])
    savings_80_20_pct = (
        (
            (always_strong_80_20_hosted - routed_80_20_hosted)
            / always_strong_80_20_hosted
        )
        * 100
        if always_strong_80_20_hosted > 0
        else 0.0
    )

    summary = {
        "config": {
            "easy_model": gateway_app.EASY_MODEL,
            "hard_model": gateway_app.HARD_MODEL,
            "fallback_model": gateway_app.FALLBACK_MODEL,
            "hosted_equivalent_rates_per_1m": gateway_app.HOSTED_EQUIVALENT_RATES,
        },
        "easy_routed": easy_stats,
        "hard_routed": hard_stats,
        "easy_on_hard_baseline": baseline_easy_stats,
        "fallback_probe": fallback_probe,
        "comparisons": {
            "routed_20_hosted_usd": round(routed_20_hosted, 6),
            "always_strong_20_hosted_usd": round(always_strong_20_hosted, 6),
            "hosted_routing_savings_20_pct": round(savings_20_pct, 1),
            "hybrid_local_easy_20_usd": round(hybrid_20_cost, 6),
            "hybrid_savings_20_pct": round(hybrid_savings_20_pct, 1),
            "easy_latency_reduction_pct": round(easy_latency_reduction_pct, 1),
            "routed_10k_80_20_hosted_usd": round(routed_80_20_hosted, 2),
            "always_strong_10k_80_20_hosted_usd": round(always_strong_80_20_hosted, 2),
            "hosted_routing_savings_80_20_pct": round(savings_80_20_pct, 1),
        },
    }

    (RESULTS_DIR / "runs.json").write_text(
        json.dumps(
            {
                "summary": summary,
                "routed_runs": routed_rows,
                "baseline_easy_on_hard": baseline_easy_on_hard_rows,
                "fallback_probe": fallback_probe,
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    all_csv_rows = routed_rows + baseline_easy_on_hard_rows + [fallback_probe]
    fieldnames = [
        "case_id",
        "route_group",
        "task",
        "requested_model",
        "model_used",
        "used_fallback",
        "latency_s",
        "prompt_tokens",
        "completion_tokens",
        "total_tokens",
        "actual_cost_usd",
        "hosted_equivalent_cost_usd",
        "quality_ok",
        "expected",
    ]
    with (RESULTS_DIR / "runs.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for row in all_csv_rows:
            writer.writerow({k: row[k] for k in fieldnames})

    summary_md = f"""# Benchmark Summary (20 Routed Runs + Baseline + Fallback Probe)

- **EASY_MODEL:** `{gateway_app.EASY_MODEL}` (local = `$0.00`; hosted small-tier eq: `gpt-4o-mini` at `$0.15/$0.60` per 1M)
- **HARD_MODEL:** `{gateway_app.HARD_MODEL}` (local = `$0.00`; hosted strong-tier eq: `gpt-4o` at `$2.50/$10.00` per 1M)
- **FALLBACK_MODEL:** `{gateway_app.FALLBACK_MODEL}`

## Route Comparison

| Route | Runs | Quality | Avg Latency (s) | P95 Latency (s) | Avg Tokens (in+out) | Actual Cost / Req (Local) | Hosted Eq. Cost / Req |
|---|---:|---:|---:|---:|---:|---:|---:|
| Easy routed (`{gateway_app.EASY_MODEL}`) | {easy_stats['count']} | {easy_stats['passed']}/{easy_stats['count']} | {easy_stats['avg_latency_s']:.3f} | {easy_stats['p95_latency_s']:.3f} | {easy_stats['avg_prompt_tokens']} + {easy_stats['avg_completion_tokens']} | $0.000000 | ${easy_stats['avg_hosted_cost_usd']:.6f} |
| Hard routed (`{gateway_app.HARD_MODEL}`) | {hard_stats['count']} | {hard_stats['passed']}/{hard_stats['count']} | {hard_stats['avg_latency_s']:.3f} | {hard_stats['p95_latency_s']:.3f} | {hard_stats['avg_prompt_tokens']} + {hard_stats['avg_completion_tokens']} | $0.000000 | ${hard_stats['avg_hosted_cost_usd']:.6f} |
| Easy on Strong baseline (`{gateway_app.HARD_MODEL}`) | {baseline_easy_stats['count']} | {baseline_easy_stats['passed']}/{baseline_easy_stats['count']} | {baseline_easy_stats['avg_latency_s']:.3f} | {baseline_easy_stats['p95_latency_s']:.3f} | {baseline_easy_stats['avg_prompt_tokens']} + {baseline_easy_stats['avg_completion_tokens']} | $0.000000 | ${baseline_easy_stats['avg_hosted_cost_usd']:.6f} |

## Live Fallback Probe
- Requested: `{fallback_probe['requested_model']}` -> Fell back to: `{fallback_probe['model_used']}`
- `used_fallback`: `{fallback_probe['used_fallback']}` | Latency: `{fallback_probe['latency_s']:.3f}s` | Quality OK: `{fallback_probe['quality_ok']}`

## Projected Savings
- **Easy-task latency reduction:** **{easy_latency_reduction_pct:.1f}%** faster vs. always using `HARD_MODEL`.
- **50/50 split (20 runs, hosted-tier pricing):** `${routed_20_hosted:.6f}` vs. `${always_strong_20_hosted:.6f}` (**{savings_20_pct:.1f}% savings**; **{hybrid_savings_20_pct:.1f}%** with local easy model).
- **80/20 production traffic split (10,000 requests, hosted-tier pricing):** `${routed_80_20_hosted:.2f}` vs. `${always_strong_80_20_hosted:.2f}` (**{savings_80_20_pct:.1f}% savings**).
"""
    (RESULTS_DIR / "summary.md").write_text(summary_md, encoding="utf-8")
    print(
        "\nSaved results to results/runs.json, results/runs.csv, and results/summary.md"
    )


if __name__ == "__main__":
    main()
