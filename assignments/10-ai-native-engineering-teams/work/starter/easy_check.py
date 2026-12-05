"""Extra run: the 10 sentiment inputs on every local model, to pick the cheapest model that
is accurate enough for the easy route. Writes results/easy-models.md and easy-models.csv."""
from __future__ import annotations

import csv
import statistics
import sys

import gateway_app as gw
from measure import OUT, SENTIMENT, price, score_sentiment

MODELS = sys.argv[1:] or ["ollama/llama3.2:1b", "ollama/llama3.2:3b", "ollama/llama3.1:8b"]


def main() -> None:
    rows = []
    for m in MODELS:
        gw._complete(m, "Say OK.", 300, 3)  # warm-up, not measured
        for i, (text, gold) in enumerate(SENTIMENT, 1):
            r = gw.call_model(m, f"Reply with one word (positive/negative/neutral): {text}", "easy")
            ref, usd = price(m, r.prompt_tokens, r.completion_tokens)
            rows.append({"model": m, "case": i, "expected": gold, "answer": r.text, "model_used": r.model,
                         "latency_s": round(r.latency_s, 3), "quality": score_sentiment(r.text, gold),
                         "ref_model": ref, "projected_cost_usd": usd})
            print(f"{m:22s} #{i:2d} {gold:8s} -> {r.text!r:14s} {r.latency_s:.2f}s")
    with open(OUT / "easy-models.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    lines = ["| model | accuracy | neutral correct | mean latency (s) |", "|---|---|---|---|"]
    for m in MODELS:
        rs = [r for r in rows if r["model"] == m]
        neu = [r for r in rs if r["expected"] == "neutral"]
        lines.append(f"| `{m}` | {sum(r['quality'] for r in rs):.0f}/10 | {sum(r['quality'] for r in neu):.0f}/{len(neu)} | "
                     f"{statistics.mean(r['latency_s'] for r in rs):.2f} |")
    (OUT / "easy-models.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
