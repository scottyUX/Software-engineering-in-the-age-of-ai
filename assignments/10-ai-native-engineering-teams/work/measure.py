"""Run 10 inputs per task through the gateway and record latency, cost and quality.

Usage:
    python measure.py                 # routed policy (easy->EASY_MODEL, hard->HARD_MODEL)
    python measure.py --baseline      # also run "always use the strong model" for comparison
    python measure.py --fallback-demo # one call with a broken primary to show the fallback

Writes results/runs.csv (one row per call) and results/summary.md (tables for writeup.md).
"""

import argparse
import csv
import statistics
from pathlib import Path

import gateway_app as gw

SENTIMENT_INPUTS = [
    ("This product totally changed my morning routine!", "positive"),
    ("Arrived broken and support never answered my emails.", "negative"),
    ("It's a phone case. It holds the phone.", "neutral"),
    ("Best purchase I've made all year, worth every penny.", "positive"),
    ("The battery dies after two hours, very disappointing.", "negative"),
    ("Delivery took five days, which is what they said.", "neutral"),
    ("I was skeptical but it works brilliantly.", "positive"),
    ("Cheap plastic that cracked on the first day.", "negative"),
    ("Comes in blue and black.", "neutral"),
    ("Not bad at all, my kids love it.", "positive"),
]

BUG_INPUTS = [
    "def avg(xs): return sum(xs) / len(xs)  # crashes on []",
    "def last(xs): return xs[len(xs)]",
    "def add_item(item, items=[]):\n    items.append(item)\n    return items",
    "for i in range(10):\n    if i = 5:\n        print(i)",
    "def is_even(n): return n % 2 == 1",
    "x = '5' + 3",
    "def fact(n): return n * fact(n - 1)",
    "with open('f.txt') as f:\n    data = f.read()\nf.write('more')",
    "nums = [1, 2, 3]\nfor n in nums:\n    if n == 2:\n        nums.remove(n)",
    "def get(d, k): return d[k] if k in d.keys else None",
]

OUT = Path(__file__).parent / "results"


def label_of(text: str) -> str:
    t = text.lower()
    for label in ("positive", "negative", "neutral"):
        if label in t:
            return label
    return "?"


def run_policy(policy: str, easy_model: str, hard_model: str) -> list[dict]:
    rows = []
    for review, expected in SENTIMENT_INPUTS:
        r = gw.call_model(easy_model, f"Reply with one word (positive/negative/neutral): {review}")
        rows.append(_row(policy, "easy", review, r, correct=label_of(r.text) == expected))
    for code in BUG_INPUTS:
        r = gw.call_model(hard_model, f"Explain the bug in this code and suggest a fix:\n{code}")
        rows.append(_row(policy, "hard", code, r, correct=None))
    return rows


def _row(policy, task, prompt, r: gw.CallResult, correct) -> dict:
    print(f"{policy:8} {task:4} {r.model:28} {r.latency_s:6.2f}s ${r.cost_usd:.6f}")
    return {
        "policy": policy,
        "task": task,
        "model": r.model,
        "fell_back": r.fell_back,
        "latency_s": round(r.latency_s, 3),
        "cost_usd": r.cost_usd,
        "prompt_tokens": r.prompt_tokens,
        "completion_tokens": r.completion_tokens,
        "correct": "" if correct is None else correct,
        "input": prompt,
        "output": r.text,
    }


def summarize(rows: list[dict]) -> str:
    lines = [
        (
            "| Policy | Task | Model | Runs | Median latency (s) | p90 latency (s) | "
            "Cost / request ($) | Total cost ($) | Accuracy |"
        ),
        "|---|---|---|---|---|---|---|---|---|",
    ]
    groups: dict[tuple, list[dict]] = {}
    for row in rows:
        groups.setdefault((row["policy"], row["task"], row["model"]), []).append(row)
    for (policy, task, model), g in groups.items():
        lat = sorted(r["latency_s"] for r in g)
        p90 = lat[min(len(lat) - 1, int(0.9 * len(lat)))]
        total = sum(r["cost_usd"] for r in g)
        graded = [r["correct"] for r in g if r["correct"] != ""]
        acc = f"{sum(graded)}/{len(graded)}" if graded else "manual"
        lines.append(
            f"| {policy} | {task} | `{model}` | {len(g)} | {statistics.median(lat):.2f} | "
            f"{p90:.2f} | {total / len(g):.6f} | {total:.6f} | {acc} |"
        )
    totals = {}
    for row in rows:
        totals[row["policy"]] = totals.get(row["policy"], 0.0) + row["cost_usd"]
    lines.append("")
    for policy, total in totals.items():
        lines.append(f"- **{policy}** total for 20 requests: ${total:.6f}")
    lines += ["", *projected_hosted_cost(rows)]
    return "\n".join(lines) + "\n"


# Hosted price projection. Local Ollama calls cost $0, which says nothing about a team that
# pays per token. This re-prices the MEASURED token counts at LiteLLM's built-in price table
# for a cheap and a strong hosted model: a projection, not a bill.
CHEAP_PRICE_AS = "gpt-4o-mini"
STRONG_PRICE_AS = "gpt-4o"


def _price(model: str, prompt_tokens: int, completion_tokens: int) -> float:
    info = gw.litellm.model_cost[model]
    return (
        prompt_tokens * info["input_cost_per_token"]
        + completion_tokens * info["output_cost_per_token"]
    )


def projected_hosted_cost(rows: list[dict]) -> list[str]:
    out = [
        (
            f"**Projected hosted cost** (measured tokens priced as `{CHEAP_PRICE_AS}` for the "
            f"cheap model and `{STRONG_PRICE_AS}` for the strong model, LiteLLM price table):"
        ),
        "",
        (
            "| Policy | Easy requests priced as | Hard requests priced as "
            "| Total, 20 requests ($) | Per 1M requests ($) |"
        ),
        "|---|---|---|---|---|",
    ]
    for policy in dict.fromkeys(r["policy"] for r in rows):
        easy_as = CHEAP_PRICE_AS if policy == "routed" else STRONG_PRICE_AS
        total = sum(
            _price(
                easy_as if r["task"] == "easy" else STRONG_PRICE_AS,
                r["prompt_tokens"],
                r["completion_tokens"],
            )
            for r in rows
            if r["policy"] == policy
        )
        per_m = total / 20 * 1_000_000
        out.append(f"| {policy} | `{easy_as}` | `{STRONG_PRICE_AS}` | {total:.6f} | {per_m:,.0f} |")
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--baseline", action="store_true")
    ap.add_argument("--fallback-demo", action="store_true")
    args = ap.parse_args()
    OUT.mkdir(exist_ok=True)

    if args.fallback_demo:
        r = gw.call_model("ollama/this-model-does-not-exist", "Reply with the word OK.")
        print(f"answered by {r.model}, fell_back={r.fell_back}, primary error: {r.error}")
        return

    rows = run_policy("routed", gw.EASY_MODEL, gw.HARD_MODEL)
    if args.baseline:
        rows += run_policy("strong", gw.HARD_MODEL, gw.HARD_MODEL)

    with open(OUT / "runs.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    (OUT / "summary.md").write_text(summarize(rows))
    print("\n" + (OUT / "summary.md").read_text())


if __name__ == "__main__":
    main()
