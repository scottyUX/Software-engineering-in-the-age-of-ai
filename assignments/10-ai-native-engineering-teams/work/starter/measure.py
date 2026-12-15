"""Measure the routing policy: 10 inputs per task, latency + cost per route.

Runs (each model is warmed up once first, so the numbers are not dominated by model load):
  routed        easy -> EASY_MODEL, hard -> HARD_MODEL           (the policy, 20 calls)
  baseline      easy -> HARD_MODEL ("always use the strong model", 10 more calls;
                the hard half of that baseline is the same as `routed`)
  cheap-on-hard hard -> EASY_MODEL (why we do NOT route hard work to the small model)
  fallback      primary forced to fail -> FALLBACK_MODEL answers (proves the fallback path)

Cost: local Ollama is $0. Because the assignment asks for provider pricing, each call's
measured tokens are also priced at LiteLLM's published per-token price of a hosted model of
the same tier (REF_PRICING below), to project what the same traffic would cost hosted.

Writes results/runs.csv, results/summary.json and results/summary.md.
"""
from __future__ import annotations

import csv
import json
import os
import re
import statistics
import sys
import time
from pathlib import Path

import litellm

import gateway_app as gw

OUT = Path(__file__).resolve().parent.parent / "results"

# Hosted model of the same tier used to project costs (prices come from LiteLLM's table).
REF_PRICING = {
    gw.EASY_MODEL: os.environ.get("EASY_REF", "gpt-4o-mini"),
    gw.FALLBACK_MODEL: os.environ.get("FALLBACK_REF", "gpt-4o-mini"),
    gw.HARD_MODEL: os.environ.get("HARD_REF", "gpt-4o"),
}

SENTIMENT = [
    ("This product totally changed my morning routine!", "positive"),
    ("Broke after two days and support never answered.", "negative"),
    ("It arrived on Tuesday in a brown box.", "neutral"),
    ("Absolutely love the battery life, best purchase this year.", "positive"),
    ("The app crashes every time I open the camera.", "negative"),
    ("The manual is 40 pages long and comes in English and Turkish.", "neutral"),
    ("Fast shipping and the fabric feels premium.", "positive"),
    ("Way too expensive for what you get. Returning it.", "negative"),
    ("The package contained the charger and a USB-C cable.", "neutral"),
    ("Customer service fixed my issue in five minutes, amazing!", "positive"),
]

# (code, rubric) - rubric is a list of keyword groups; a group counts if any word matches.
BUGS = [
    ("def avg(xs): return sum(xs) / len(xs)  # crashes on []",
     [["zerodivision", "division by zero", "divide by zero", "empty"], ["if not xs", "len(xs) == 0", "return 0", "return none", "check"]]),
    ("def last(items): return items[len(items)]",
     [["indexerror", "out of range", "index"], ["len(items) - 1", "items[-1]", "-1"]]),
    ("def add_item(item, bucket=[]):\n    bucket.append(item)\n    return bucket",
     [["mutable default", "default argument", "shared", "same list"], ["none", "bucket=None"]]),
    ("for i in range(1, 10):\n    print(numbers[i])  # meant to print all 10 numbers",
     [["off-by-one", "off by one", "skips", "first element", "index 0", "starts at 1"], ["range(10)", "range(0", "range(len"]]),
    ("if user.age = 18:\n    print('adult')",
     [["assignment", "syntaxerror", "syntax error", "single ="], ["==", ">="]]),
    ("total = 0\nfor price in prices:\n    total = price\nprint(total)",
     [["overwrit", "replac", "reassign", "only the last", "last price", "instead of add"], ["+=", "total + price", "sum("]]),
    ("query = f\"SELECT * FROM users WHERE name = '{name}'\"\ncursor.execute(query)",
     [["sql injection", "injection"], ["parameter", "placeholder", "?", "%s"]]),
    ("while n > 0:\n    print(n)\n# n is never changed",
     [["infinite loop", "never ends", "never terminates", "forever"], ["n -= 1", "n = n - 1", "decrement"]]),
    ("def is_even(n): return n % 2 == 1",
     [["odd", "wrong", "inverted", "returns true for odd", "opposite"], ["== 0"]]),
    ("with open('data.txt') as f:\n    lines = f.readlines()\nprint(f.read())",
     [["closed", "valueerror", "i/o operation", "outside"], ["inside", "indent", "lines", "within the with"]]),
]


def price(model: str, prompt_tokens: int, completion_tokens: int) -> tuple[str, float]:
    ref = REF_PRICING.get(model, "gpt-4o-mini")
    info = litellm.model_cost.get(ref, {})
    usd = prompt_tokens * info.get("input_cost_per_token", 0) + completion_tokens * info.get(
        "output_cost_per_token", 0
    )
    return ref, usd


def score_sentiment(answer: str, expected: str) -> float:
    words = re.findall(r"[a-z]+", answer.lower())
    return 1.0 if words and words[0] == expected else 0.0


def score_bug(answer: str, rubric: list[list[str]]) -> float:
    low = answer.lower()
    return sum(any(k in low for k in group) for group in rubric) / len(rubric)


def run(label: str, task: str, model: str, cases, rows: list[dict]) -> None:
    for i, (inp, gold) in enumerate(cases, 1):
        prompt = (
            f"Reply with one word (positive/negative/neutral): {inp}"
            if task == "easy"
            else f"Explain the bug in this code and suggest a fix:\n{inp}"
        )
        try:
            r = gw.call_model(model, prompt, task)
        except gw.GatewayError as exc:
            print(f"  {label} {task} #{i}: FAILED {exc}")
            rows.append({"run": label, "task": task, "case": i, "primary": model, "model": "", "fell_back": "",
                         "latency_s": "", "prompt_tokens": 0, "completion_tokens": 0, "local_cost_usd": 0,
                         "ref_model": "", "projected_cost_usd": 0, "quality": 0, "answer": f"ERROR {exc}"})
            continue
        ref, usd = price(r.model, r.prompt_tokens, r.completion_tokens)
        q = score_sentiment(r.text, gold) if task == "easy" else score_bug(r.text, gold)
        rows.append({
            "run": label, "task": task, "case": i, "primary": r.primary, "model": r.model,
            "fell_back": r.fell_back, "latency_s": round(r.latency_s, 3), "prompt_tokens": r.prompt_tokens,
            "completion_tokens": r.completion_tokens, "local_cost_usd": 0.0, "ref_model": ref,
            "projected_cost_usd": round(usd, 8), "quality": round(q, 2), "answer": r.text.replace("\n", " ")[:400],
        })
        print(f"  {label:13s} {task} #{i:2d} {r.model:22s} {r.latency_s:6.2f}s q={q:.2f}")


def summarize(rows: list[dict]) -> dict:
    groups: dict[str, list[dict]] = {}
    for r in rows:
        if r["model"]:
            groups.setdefault(f"{r['run']}|{r['task']}|{r['model']}", []).append(r)
    out = {}
    for key, rs in groups.items():
        lat = [r["latency_s"] for r in rs]
        out[key] = {
            "n": len(rs),
            "latency_mean_s": round(statistics.mean(lat), 2),
            "latency_p50_s": round(statistics.median(lat), 2),
            "latency_max_s": round(max(lat), 2),
            "tokens_in_mean": round(statistics.mean(r["prompt_tokens"] for r in rs), 1),
            "tokens_out_mean": round(statistics.mean(r["completion_tokens"] for r in rs), 1),
            "local_cost_per_req_usd": 0.0,
            "ref_model": rs[0]["ref_model"],
            "projected_cost_per_req_usd": statistics.mean(r["projected_cost_usd"] for r in rs),
            "quality_mean": round(statistics.mean(r["quality"] for r in rs), 2),
        }
    return out


def main() -> None:
    OUT.mkdir(exist_ok=True)
    rows: list[dict] = []
    cold = {}
    print("Warm-up (model load, excluded from the stats):")
    for m in dict.fromkeys([gw.EASY_MODEL, gw.HARD_MODEL, gw.FALLBACK_MODEL]):
        t = time.perf_counter()
        try:
            gw._complete(m, "Say OK.", 300, 3)
            cold[m] = round(time.perf_counter() - t, 2)
        except Exception as exc:  # noqa: BLE001
            cold[m] = f"error: {exc}"[:200]
        print(f"  {m}: {cold[m]}")

    print("\nRouted policy (the 20 required runs):")
    run("routed", "easy", gw.pick_model("easy"), SENTIMENT, rows)
    run("routed", "hard", gw.pick_model("hard"), BUGS, rows)
    print("\nBaseline 'always strong' - easy task on HARD_MODEL:")
    run("baseline", "easy", gw.HARD_MODEL, SENTIMENT, rows)
    print("\nCheap model on the hard task (for comparison):")
    run("cheap-on-hard", "hard", gw.EASY_MODEL, BUGS, rows)

    print("\nFallback demo:")
    demos = []
    # 1) the primary model does not exist -> provider error -> fallback answers
    r = gw.call_model("ollama/this-model-does-not-exist",
                      "Reply with one word (positive/negative/neutral): I love it!", "easy")
    demos.append({"case": "unknown primary model", "primary": r.primary, "answered_by": r.model,
                  "fell_back": r.fell_back, "latency_s": round(r.latency_s, 2), "error": r.errors[0],
                  "answer": r.text[:200]})
    print(f"  {demos[-1]}")
    # 2) the primary times out (0.01 s limit on HARD_MODEL only) -> fallback answers
    orig = gw._complete

    def slow_primary(model, prompt, timeout, max_tokens):
        return orig(model, prompt, 0.01 if model == gw.HARD_MODEL else timeout, max_tokens)

    gw._complete = slow_primary
    try:
        r = gw.call_model(gw.HARD_MODEL,
                          "Explain the bug in this code and suggest a fix:\nx = [1, 2, 3]\nprint(x[3])", "hard")
        demos.append({"case": "primary timeout", "primary": r.primary, "answered_by": r.model,
                      "fell_back": r.fell_back, "latency_s": round(r.latency_s, 2), "error": r.errors[0],
                      "answer": r.text[:200]})
    except gw.GatewayError as exc:
        demos.append({"case": "primary timeout", "error": str(exc)})
    finally:
        gw._complete = orig
    print(f"  {demos[-1]}")
    # loop guard: primary == fallback and it fails -> raises, no second attempt
    orig = gw._complete
    calls = {"n": 0}

    def always_fail(*a, **k):
        calls["n"] += 1
        raise RuntimeError("simulated outage")

    gw._complete = always_fail
    try:
        gw.call_model(gw.EASY_MODEL, "hi", "easy")
        guard = "no error?!"
    except gw.GatewayError as exc:
        guard = f"GatewayError after {calls['n']} attempts: {str(exc)[:120]}"
    finally:
        gw._complete = orig
    demos.append({"case": "total outage (primary and fallback fail)", "result": guard})
    print(f"  {demos[-1]}")

    summary = summarize(rows)
    with open(OUT / "runs.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    meta = {
        "models": {"EASY_MODEL": gw.EASY_MODEL, "HARD_MODEL": gw.HARD_MODEL, "FALLBACK_MODEL": gw.FALLBACK_MODEL},
        "reference_pricing": {
            m: {"ref": ref, **{k: litellm.model_cost.get(ref, {}).get(k) for k in ("input_cost_per_token", "output_cost_per_token")}}
            for m, ref in REF_PRICING.items()
        },
        "litellm_version": getattr(litellm, "__version__", None) or __import__("importlib.metadata").metadata.version("litellm"),
        "python": sys.version.split()[0],
        "cold_start_s": cold,
        "summary": summary,
        "fallback_demo": demos,
        "measured_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    (OUT / "summary.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")

    lines = ["| run | task | model | n | mean latency (s) | p50 (s) | max (s) | tokens in/out | local $/req | projected $/req (ref) | quality |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for key, s in summary.items():
        run_, task, model = key.split("|")
        lines.append(f"| {run_} | {task} | `{model}` | {s['n']} | {s['latency_mean_s']} | {s['latency_p50_s']} | "
                     f"{s['latency_max_s']} | {s['tokens_in_mean']}/{s['tokens_out_mean']} | $0 | "
                     f"${s['projected_cost_per_req_usd']:.6f} ({s['ref_model']}) | {s['quality_mean']} |")
    (OUT / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n" + "\n".join(lines))
    print(f"\nWrote {OUT}")


if __name__ == "__main__":
    main()
