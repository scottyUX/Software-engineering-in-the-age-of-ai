"""Reproducible latency / cost / quality benchmark for the Week 10 gateway.

Every request goes through gateway_app (route() or call_model()), i.e. through LiteLLM.
Nothing here is mocked: run it against real models.

Phases (each recorded separately, nothing is dropped):
  warmup    1 untimed-for-stats call per model, so cold model loading does not skew results
  routed    the 20 required runs: 10 sentiment (easy) + 10 bug-explanation (hard), task-aware
  baseline  the same 10 sentiment inputs with policy "always_strong" (HARD_MODEL)
  probe     the same 10 bug inputs sent to EASY_MODEL (quality check for "always cheap")

Usage:
  python benchmark.py                      # full run, writes results/
  python benchmark.py --skip-probe         # only warmup + routed + baseline
  python benchmark.py --summarize-only results/benchmark_runs.json   # recompute summary
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import platform
import re
import statistics
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import gateway_app as gw

HERE = Path(__file__).resolve().parent

# --- Inputs ------------------------------------------------------------------------
SENTIMENT_INPUTS = [
    ("S01", "This product totally changed my morning routine!", "positive"),
    ("S02", "The battery died after two days and support never answered my emails.", "negative"),
    ("S03", "The package arrived on Tuesday and contained the charger and a manual.", "neutral"),
    ("S04", "Absolutely love the new update, the app feels twice as fast.", "positive"),
    ("S05", "Worst hotel stay ever: dirty sheets, noisy street, rude staff.", "negative"),
    ("S06", "The meeting has been moved to 3 pm in room B.", "neutral"),
    ("S07", "Great value for the price, I would happily buy it again.", "positive"),
    ("S08", "The zipper broke the first time I used the bag. Very disappointed.", "negative"),
    ("S09", "The book has 320 pages and is available in paperback.", "neutral"),
    ("S10", "Customer service fixed my issue in five minutes, impressive!", "positive"),
]

# (id, code, identify-keywords, fix-keywords) — keywords drive a coarse automatic check
# that complements the manual review documented in writeup.md.
BUG_INPUTS = [
    ("B01", "def avg(xs): return sum(xs) / len(xs)  # crashes on []",
     ["empty", "zero"], ["if not xs", "len(xs) == 0", "if len(xs)", "return 0", "return none", "raise"]),
    ("B02", "def last(items):\n    return items[len(items)]",
     ["index", "out of range", "len(items) - 1", "off-by-one", "off by one"],
     ["len(items) - 1", "items[-1]", "len(items)-1"]),
    ("B03", "def add_item(item, bucket=[]):\n    bucket.append(item)\n    return bucket",
     ["mutable default", "shared", "same list", "persist"], ["none", "bucket=none"]),
    ("B04", "def is_admin(user):\n    if user.role = 'admin':\n        return True\n    return False",
     ["assignment", "==", "syntax"], ["=="]),
    ("B05", "count = 0\nfor i in range(1, 10):\n    count += 1\nprint(count)  # expected to count 1..10",
     ["range", "exclusive", "off-by-one", "off by one", "11", "9 "], ["range(1, 11)", "range(1,11)", "11"]),
    ("B06", "def read_config(path):\n    f = open(path)\n    return f.read()",
     ["close", "leak", "never closed", "not closed"], ["with open", "f.close", "close()"]),
    ("B07", "nums = [1, 2, 3, 4]\nfor n in nums:\n    if n % 2 == 0:\n        nums.remove(n)\nprint(nums)",
     ["modif", "while iterating", "skip", "remov"], ["copy", "comprehension", "[:]", "nums[:]", "list("]),
    ("B08", "def total_price(price, qty):\n    return price + qty",
     ["add", "multipl", "+", "sum"], ["*", "price * qty"]),
    ("B09", "def find_user(users, name):\n    for u in users:\n        if u['name'] == name:\n            return u\n    return users[0]",
     ["wrong user", "first user", "users[0]", "not found", "incorrect"], ["return none", "raise", "none"]),
    ("B10", "def fib(n):\n    return fib(n - 1) + fib(n - 2)",
     ["base case", "infinite", "recursion"], ["if n <= 1", "if n < 2", "if n == 0", "base case", "if n <= 0"]),
]

LABELS = ("positive", "negative", "neutral")


# --- Quality helpers ---------------------------------------------------------------
def parse_sentiment(text: str) -> str | None:
    """First sentiment label mentioned in the model output, or None."""
    match = re.search(r"\b(positive|negative|neutral)\b", text.lower())
    return match.group(1) if match else None


def keyword_hit(text: str, keywords: list[str]) -> bool:
    lowered = text.lower()
    return any(k.lower() in lowered for k in keywords)


# --- Statistics --------------------------------------------------------------------
def percentile(values: list[float], pct: float) -> float | None:
    """Nearest-rank percentile (no interpolation)."""
    if not values:
        return None
    ordered = sorted(values)
    rank = max(1, math.ceil(pct / 100 * len(ordered)))
    return ordered[rank - 1]


def summarize_group(records: list[dict]) -> dict:
    ok = [r for r in records if r["success"]]
    lat = [r["latency_s"] for r in ok]
    costs = [r["cost_usd"] for r in ok if r["cost_usd"] is not None]
    missing_cost = sum(1 for r in ok if r["cost_usd"] is None)
    out = {
        "requests": len(records),
        "successful": len(ok),
        "failed": len(records) - len(ok),
        "fallback_count": sum(1 for r in records if r["fallback_used"]),
        "avg_latency_s": round(statistics.mean(lat), 3) if lat else None,
        "median_latency_s": round(statistics.median(lat), 3) if lat else None,
        "p95_latency_s": round(percentile(lat, 95), 3) if lat else None,
        "min_latency_s": round(min(lat), 3) if lat else None,
        "max_latency_s": round(max(lat), 3) if lat else None,
        "total_latency_s": round(sum(lat), 3) if lat else None,
        "total_cost_usd": round(sum(costs), 8) if costs or not ok else None,
        "avg_cost_per_request_usd": round(sum(costs) / len(costs), 8) if costs else None,
        "requests_missing_cost": missing_cost,
        "input_tokens": sum(r["input_tokens"] or 0 for r in ok),
        "output_tokens": sum(r["output_tokens"] or 0 for r in ok),
        "requests_missing_tokens": sum(1 for r in ok if r["input_tokens"] is None),
        "models_used": sorted({r["model_used"] for r in ok if r["model_used"]}),
    }
    sentiment = [r for r in records if r.get("expected_label")]
    if sentiment:
        out["sentiment_accuracy"] = f"{sum(1 for r in sentiment if r['sentiment_correct'])}/{len(sentiment)}"
    bugs = [r for r in records if r.get("bug_identified") is not None]
    if bugs:
        out["bug_identified_auto"] = f"{sum(1 for r in bugs if r['bug_identified'])}/{len(bugs)}"
        out["bug_fix_suggested_auto"] = f"{sum(1 for r in bugs if r['bug_fix_suggested'])}/{len(bugs)}"
    return out


def savings(baseline_cost: float | None, routing_cost: float | None) -> dict:
    """Savings (%) = (Baseline - Routing) / Baseline * 100; undefined when baseline is $0."""
    if baseline_cost is None or routing_cost is None:
        return {"absolute_usd": None, "percent": None, "note": "cost unknown for some requests"}
    absolute = baseline_cost - routing_cost
    if baseline_cost == 0:
        return {"absolute_usd": round(absolute, 8), "percent": None,
                "note": "baseline API cost is $0 (all local); percentage savings is undefined"}
    return {"absolute_usd": round(absolute, 8),
            "percent": round(absolute / baseline_cost * 100, 2), "note": ""}


def build_summary(records: list[dict]) -> dict:
    def group(phase, task=None):
        return [r for r in records if r["phase"] == phase and (task is None or r["task"] == task)]

    summary = {
        "routed": {
            "sentiment (easy)": summarize_group(group("routed", "sentiment")),
            "bug-explanation (hard)": summarize_group(group("routed", "bug-explanation")),
            "all 20": summarize_group(group("routed")),
        },
        "baseline": {"sentiment via HARD_MODEL": summarize_group(group("baseline", "sentiment"))},
        "probe": {"bug-explanation via EASY_MODEL": summarize_group(group("probe", "bug-explanation"))},
        "warmup": summarize_group(group("warmup")),
    }
    routed_easy = summary["routed"]["sentiment (easy)"]
    routed_hard = summary["routed"]["bug-explanation (hard)"]
    base_easy = summary["baseline"]["sentiment via HARD_MODEL"]
    if base_easy["requests"]:
        routing_cost = summary["routed"]["all 20"]["total_cost_usd"]
        # Always-strong = sentiment on HARD_MODEL (measured) + hard task on HARD_MODEL
        # (identical to the routed hard runs, so those measurements are reused).
        baseline_cost = (None if base_easy["total_cost_usd"] is None
                         or routed_hard["total_cost_usd"] is None
                         else base_easy["total_cost_usd"] + routed_hard["total_cost_usd"])
        comparison = {
            "routing_total_cost_usd": routing_cost,
            "always_strong_total_cost_usd": baseline_cost,
            "savings": savings(baseline_cost, routing_cost),
        }
        if routed_easy["avg_latency_s"] is not None and base_easy["avg_latency_s"] is not None:
            comparison.update({
                "sentiment_avg_latency_routed_s": routed_easy["avg_latency_s"],
                "sentiment_avg_latency_always_strong_s": base_easy["avg_latency_s"],
                "sentiment_avg_latency_diff_s": round(base_easy["avg_latency_s"] - routed_easy["avg_latency_s"], 3),
                "sentiment_speedup_x": round(base_easy["avg_latency_s"] / routed_easy["avg_latency_s"], 2),
                "sentiment_total_latency_routed_s": routed_easy["total_latency_s"],
                "sentiment_total_latency_always_strong_s": base_easy["total_latency_s"],
            })
        summary["comparison"] = comparison
    return summary


# --- Running -----------------------------------------------------------------------
def run_one(run_id: str, phase: str, task: str, input_id: str, text: str, *,
            policy: str | None = None, model: str | None = None,
            expected_label: str | None = None, bug_keywords=None) -> dict:
    prompt = (gw.SENTIMENT_PROMPT.format(review=text) if task == "sentiment"
              else gw.BUG_PROMPT.format(code=text))
    selected = model or gw.select_model(task, policy or "task_aware")
    record = {
        "run_id": run_id, "phase": phase, "policy": policy or "direct", "task": task,
        "input_id": input_id, "input": text, "selected_model": selected,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    try:
        res = (gw.route(task, prompt, policy=policy) if policy
               else gw.call_model(model, prompt))
        record.update({
            "model_used": res.model_used, "fallback_used": res.fallback_used,
            "latency_s": round(res.latency_s, 4), "input_tokens": res.input_tokens,
            "output_tokens": res.output_tokens, "cost_usd": res.cost_usd,
            "cost_source": res.cost_source, "success": True, "error": "",
            "attempts": res.attempts, "output": res.text,
        })
    except gw.GatewayError as exc:
        record.update({
            "model_used": None, "fallback_used": len(exc.attempts) > 1, "latency_s": None,
            "input_tokens": None, "output_tokens": None, "cost_usd": None, "cost_source": "",
            "success": False, "error": gw.redact(str(exc)), "attempts": exc.attempts, "output": "",
        })
    record["expected_label"] = expected_label
    if expected_label:
        pred = parse_sentiment(record["output"])
        record["predicted_label"] = pred
        record["sentiment_correct"] = pred == expected_label
    if bug_keywords:
        ident, fix = bug_keywords
        record["bug_identified"] = keyword_hit(record["output"], ident) if record["success"] else False
        record["bug_fix_suggested"] = keyword_hit(record["output"], fix) if record["success"] else False
    status = "OK " if record["success"] else "ERR"
    print(f"{status} {run_id:<4} {phase:<8} {task:<15} {record['model_used'] or '-':<24} "
          f"{record['latency_s'] if record['latency_s'] is not None else '-'}s "
          f"fallback={record['fallback_used']}", flush=True)
    return record


def environment_snapshot() -> dict:
    def sh(cmd):
        try:
            return subprocess.run(cmd, capture_output=True, text=True, timeout=20).stdout.strip()
        except Exception as exc:  # noqa: BLE001
            return f"unavailable: {type(exc).__name__}"
    import importlib.metadata as md
    return {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "python": sys.version.split()[0], "platform": platform.platform(),
        "machine": platform.machine(), "litellm": md.version("litellm"),
        "ollama_version": sh(["ollama", "--version"]),
        "ollama_list": sh(["ollama", "list"]), "ollama_ps": sh(["ollama", "ps"]),
        "config": {"EASY_MODEL": gw.EASY_MODEL, "HARD_MODEL": gw.HARD_MODEL,
                   "FALLBACK_MODEL": gw.FALLBACK_MODEL, "TIMEOUT_S": gw.TIMEOUT_S,
                   "FALLBACK_TIMEOUT_S": gw.FALLBACK_TIMEOUT_S, "TEMPERATURE": gw.TEMPERATURE,
                   "SENTIMENT_PROMPT_VERSION": gw.SENTIMENT_PROMPT_VERSION},
    }


CSV_FIELDS = ["run_id", "phase", "policy", "task", "input_id", "selected_model", "model_used",
              "fallback_used", "latency_s", "input_tokens", "output_tokens", "cost_usd",
              "cost_source", "success", "error", "expected_label", "predicted_label",
              "sentiment_correct", "bug_identified", "bug_fix_suggested", "timestamp_utc",
              "input", "output"]


def write_outputs(out_dir: Path, records: list[dict], env: dict | None) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    summary = build_summary(records)
    payload = {"environment": env, "records": records} if env else {"records": records}
    if env:
        (out_dir / "benchmark_runs.json").write_text(json.dumps(payload, indent=2) + "\n")
        with open(out_dir / "benchmark_runs.csv", "w", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=CSV_FIELDS, extrasaction="ignore")
            writer.writeheader()
            for r in records:
                writer.writerow({k: r.get(k) for k in CSV_FIELDS})
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    return summary


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=str(HERE / "results"))
    ap.add_argument("--skip-baseline", action="store_true")
    ap.add_argument("--skip-probe", action="store_true")
    ap.add_argument("--summarize-only", metavar="RUNS_JSON")
    args = ap.parse_args(argv)

    if args.summarize_only:
        records = json.loads(Path(args.summarize_only).read_text())["records"]
        print(json.dumps(write_outputs(Path(args.out), records, None), indent=2))
        return 0

    env = environment_snapshot()
    records: list[dict] = []
    for i, model in enumerate(dict.fromkeys([gw.EASY_MODEL, gw.HARD_MODEL]), 1):
        records.append(run_one(f"W{i:02d}", "warmup", "sentiment", "S01", SENTIMENT_INPUTS[0][1],
                               model=model, expected_label=SENTIMENT_INPUTS[0][2]))
    n = 0
    for sid, text, label in SENTIMENT_INPUTS:
        n += 1
        records.append(run_one(f"R{n:02d}", "routed", "sentiment", sid, text,
                               policy="task_aware", expected_label=label))
    for bid, code, ident, fix in BUG_INPUTS:
        n += 1
        records.append(run_one(f"R{n:02d}", "routed", "bug-explanation", bid, code,
                               policy="task_aware", bug_keywords=(ident, fix)))
    if not args.skip_baseline:
        for i, (sid, text, label) in enumerate(SENTIMENT_INPUTS, 1):
            records.append(run_one(f"A{i:02d}", "baseline", "sentiment", sid, text,
                                   policy="always_strong", expected_label=label))
    if not args.skip_probe:
        for i, (bid, code, ident, fix) in enumerate(BUG_INPUTS, 1):
            records.append(run_one(f"P{i:02d}", "probe", "bug-explanation", bid, code,
                                   model=gw.EASY_MODEL, bug_keywords=(ident, fix)))
    env["ollama_ps_after"] = environment_snapshot()["ollama_ps"]
    summary = write_outputs(Path(args.out), records, env)
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
