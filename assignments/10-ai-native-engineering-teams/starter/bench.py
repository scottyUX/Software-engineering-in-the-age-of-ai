"""Run 10 inputs per task through the router, plus an "always strong" baseline and a
forced-fallback check. Writes results.md (numbers only — no keys)."""
import statistics as st

import gateway_app as g

REVIEWS = [
    ("This product totally changed my morning routine!", "positive"),
    ("Broke after two days. Waste of money.", "negative"),
    ("It arrived on Tuesday.", "neutral"),
    ("Absolutely love it, buying another for my sister.", "positive"),
    ("The battery dies before lunch, very disappointing.", "negative"),
    ("It's a blue mug. It holds coffee.", "neutral"),
    ("Customer support fixed my issue in five minutes, amazing.", "positive"),
    ("Smells like burnt plastic every time I turn it on.", "negative"),
    ("Fine, nothing special either way.", "neutral"),
    ("Best headphones I've owned, the noise cancelling is superb.", "positive"),
]
BUGS = [
    "def avg(xs): return sum(xs) / len(xs)",
    "def last(xs): return xs[len(xs)]",
    "def add(item, bag=[]):\n    bag.append(item)\n    return bag",
    "for i in range(10):\n    if i = 5: print(i)",
    "def fact(n): return n * fact(n - 1)",
    "data = {'a': 1}\nfor k in data: data[k+'x'] = 2",
    "def is_even(n): return n % 2 == 1",
    "s = '5' + 3",
    "with open('f.txt') as f: pass\nprint(f.read())",
    "def find(xs, t):\n    lo, hi = 0, len(xs)\n    while lo < hi:\n        mid = (lo+hi)//2\n        if xs[mid] < t: lo = mid\n        else: hi = mid\n    return lo",
]


def run(label, fn_model, items, prompt_fn):
    g.CALL_LOG.clear()
    outs = []
    for x in items:
        outs.append(g.call_model(fn_model, prompt_fn(x)))
    lat = [r["latency"] for r in g.CALL_LOG if r["ok"]]
    cost = sum(r["cost"] for r in g.CALL_LOG)
    return {"label": label, "model": fn_model, "n": len(items), "p50": st.median(lat),
            "mean": st.mean(lat), "max": max(lat), "cost": cost, "per_req": cost / len(items),
            "outs": outs, "fallbacks": sum(1 for r in g.CALL_LOG if r.get("fallback"))}


def sentiment_prompt(r):
    return f"Reply with one word (positive/negative/neutral): {r[0]}"


def bug_prompt(c):
    return f"Explain the bug in this code and suggest a fix:\n{c}"


def accuracy(res):
    return sum(o.lower().strip(" .!") .startswith(exp) for o, (_, exp) in zip(res["outs"], REVIEWS))


if __name__ == "__main__":
    g.call_model(g.EASY_MODEL, "hi")  # warm-up: load the local model so cold start isn't counted
    easy = run("easy -> EASY_MODEL", g.EASY_MODEL, REVIEWS, sentiment_prompt)
    hard = run("hard -> HARD_MODEL", g.HARD_MODEL, BUGS, bug_prompt)
    base = run("easy -> HARD_MODEL (baseline)", g.HARD_MODEL, REVIEWS, sentiment_prompt)

    # Fallback check: a primary that cannot exist must fail over to FALLBACK_MODEL.
    g.CALL_LOG.clear()
    fb_out = g.call_model("ollama/does-not-exist", sentiment_prompt(REVIEWS[0]))
    fb_log = [(r["model"], r["ok"], r.get("error", "")) for r in g.CALL_LOG]
    assert fb_log[0][1] is False and fb_log[-1] == (g.FALLBACK_MODEL, True, ""), fb_log

    rows = [easy, hard, base]
    routed = easy["cost"] + hard["cost"]
    always_strong = base["cost"] + hard["cost"]
    lines = [
        "| Route | Model | n | p50 latency (s) | mean (s) | max (s) | total cost ($) | cost/request ($) |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        lines.append(f"| {r['label']} | `{r['model']}` | {r['n']} | {r['p50']:.2f} | {r['mean']:.2f} "
                     f"| {r['max']:.2f} | {r['cost']:.6f} | {r['per_req']:.7f} |")
    lines += [
        "",
        f"- Sentiment accuracy (vs. hand labels): EASY_MODEL {accuracy(easy)}/10, HARD_MODEL {accuracy(base)}/10",
        f"- Routed total (20 calls): ${routed:.6f}; always-strong total: ${always_strong:.6f}; "
        f"savings: {100 * (1 - routed / always_strong):.1f}%",
        f"- Fallback check: {fb_log} -> output `{fb_out[:40]}`",
        "",
        "## Sample outputs",
        *[f"- sentiment: `{REVIEWS[i][0]}` -> **{easy['outs'][i]}**" for i in range(10)],
        "",
        f"- bug #1 (`{BUGS[0]}`) ->\n\n> " + hard["outs"][0][:600].replace("\n", "\n> "),
    ]
    open("results.md", "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("\n".join(lines[:8]))
