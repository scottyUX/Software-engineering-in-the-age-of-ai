"""Run 10 inputs per task through the gateway and record latency, tokens and cost.

Two passes over the same 20 inputs:
  routed   - easy -> EASY_MODEL, hard -> HARD_MODEL (the policy under test)
  baseline - every request -> HARD_MODEL ("always use the strong model")

Each answer is also checked for quality: the sentiment label must match, and the bug
explanation must mention the real cause (keyword check, then read by hand).

Local models cost $0, so cost is also projected at hosted prices from the measured token
counts: the cheap tier priced as PRICE_CHEAP and the strong tier as PRICE_STRONG
(LiteLLM's price map). Writes results/raw.json and results/summary.md.
"""
import json
import statistics
from pathlib import Path

import litellm

import gateway_app as gw

PRICE_CHEAP = "gpt-4o-mini"
PRICE_STRONG = "gpt-4o"

REVIEWS = [
    ("This product totally changed my morning routine!", "positive"),
    ("Broke after two days and support never answered.", "negative"),
    ("It arrived on Tuesday in a brown box.", "neutral"),
    ("Absolutely love the battery life, best purchase this year.", "positive"),
    ("The app crashes every time I open the settings page.", "negative"),
    ("It does what the description says, nothing more.", "neutral"),
    ("Terrible fit, the sleeves are way too short.", "negative"),
    ("Five stars, my kids use it every single day.", "positive"),
    ("The manual is printed in English and German.", "neutral"),
    ("Not worth the money, I returned it.", "negative"),
]

# (code, keywords: at least one must appear in a correct explanation)
BUGS = [
    ("def avg(xs): return sum(xs) / len(xs)  # crashes on []",
     ["empty", "zero", "zerodivision"]),
    ("def last(xs): return xs[len(xs)]",
     ["index", "len(xs) - 1", "len(xs)-1", "out of range", "xs[-1]"]),
    ("def add_item(item, bucket=[]):\n    bucket.append(item)\n    return bucket",
     ["mutable", "default", "shared"]),
    ("for i in range(1, 10):\n    print(i)  # meant to print 1..10",
     ["range(1, 11)", "range(1,11)", "exclusive", "off-by-one", "off by one"]),
    ("def is_even(n): return n % 2 == 1",
     ["== 0", "odd", "inverted", "wrong", "opposite"]),
    ("if x = 5:\n    print('five')",
     ["==", "assignment", "comparison"]),
    ("count = 0\ndef inc():\n    count += 1",
     ["global", "unboundlocal", "local variable"]),
    ("nums = [1, 2, 3, 4]\nfor n in nums:\n    if n % 2 == 0:\n        nums.remove(n)",
     ["modif", "while iterating", "skip", "copy", "comprehension"]),
    ("def read(path):\n    f = open(path)\n    return f.read()",
     ["close", "with open", "context manager", "leak"]),
    ("total = '0'\nfor p in [10, 20]:\n    total += p",
     ["str", "string", "type", "concatenat"]),
]


def check_sentiment(text: str, expected: str) -> bool:
    words = text.lower().replace(".", " ").split()
    return bool(words) and expected in words[:3]


def check_bug(text: str, keywords: list[str]) -> bool:
    low = text.lower()
    return any(k.lower() in low for k in keywords)


def projected(model_tier: str, r: dict) -> float:
    p, c = litellm.cost_per_token(model=model_tier, prompt_tokens=r["prompt_tokens"],
                                  completion_tokens=r["completion_tokens"])
    return p + c


def run_pass(name: str, easy_model: str, hard_model: str) -> list[dict]:
    gw.ROUTES.update({"easy": easy_model, "hard": hard_model})
    rows = []
    for i, (review, expected) in enumerate(REVIEWS, 1):
        r = gw.route("easy", gw.SENTIMENT_PROMPT.format(review=review))
        tier = PRICE_STRONG if r["model"] == gw.HARD_MODEL else PRICE_CHEAP
        rows.append({**r, "pass": name, "task": "easy", "n": i, "ok":
                     check_sentiment(r["text"], expected), "projected_usd": projected(tier, r)})
    for i, (code, kws) in enumerate(BUGS, 1):
        r = gw.route("hard", gw.BUG_PROMPT.format(code=code))
        tier = PRICE_STRONG if r["model"] == gw.HARD_MODEL else PRICE_CHEAP
        rows.append({**r, "pass": name, "task": "hard", "n": i, "ok":
                     check_bug(r["text"], kws), "projected_usd": projected(tier, r)})
    return rows


def summarize(rows: list[dict]) -> str:
    out = ["| Pass | Task | Model | Runs | Median latency (s) | p90 latency (s) | "
           "Avg tokens in/out | Actual $/req | Projected hosted $/req | Quality |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    totals = {}
    for pass_name in ("routed", "baseline"):
        for task in ("easy", "hard"):
            rs = [r for r in rows if r["pass"] == pass_name and r["task"] == task]
            lat = sorted(r["latency_s"] for r in rs)
            p90 = lat[int(0.9 * (len(lat) - 1))]
            models = ", ".join(sorted({r["model"] for r in rs}))
            out.append(
                f"| {pass_name} | {task} | {models} | {len(rs)} | "
                f"{statistics.median(lat):.2f} | {p90:.2f} | "
                f"{statistics.mean(r['prompt_tokens'] for r in rs):.0f} / "
                f"{statistics.mean(r['completion_tokens'] for r in rs):.0f} | "
                f"{statistics.mean(r['cost_usd'] for r in rs):.6f} | "
                f"{statistics.mean(r['projected_usd'] for r in rs):.6f} | "
                f"{sum(r['ok'] for r in rs)}/{len(rs)} |")
        pr = [r for r in rows if r["pass"] == pass_name]
        totals[pass_name] = (sum(r["projected_usd"] for r in pr), sum(r["latency_s"] for r in pr))
    (rc, rl), (bc, bl) = totals["routed"], totals["baseline"]
    out += ["", f"Projected hosted cost for the 20 requests: routed ${rc:.6f} vs "
            f"baseline ${bc:.6f} (saving {100 * (1 - rc / bc):.1f}%).",
            f"Total wall time: routed {rl:.1f}s vs baseline {bl:.1f}s."]
    return "\n".join(out)


if __name__ == "__main__":
    # Warm-up: load each model into memory once so the first measured call
    # does not include Ollama's model-load time.
    for m in {gw.EASY_MODEL, gw.HARD_MODEL}:
        gw.call_model(m, "Say ok.")
    rows = run_pass("routed", gw.EASY_MODEL, gw.HARD_MODEL)
    rows += run_pass("baseline", gw.HARD_MODEL, gw.HARD_MODEL)
    outdir = Path(__file__).parent / "results"
    outdir.mkdir(exist_ok=True)
    (outdir / "raw.json").write_text(json.dumps(rows, indent=2))
    summary = summarize(rows)
    (outdir / "summary.md").write_text(summary + "\n")
    print(summary)
