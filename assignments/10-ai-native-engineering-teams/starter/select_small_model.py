"""Prompt + small-model selection for the sentiment route, on a held-out DEV set.

The benchmark inputs in benchmark.py are NOT used here, so the choice is not tuned on the
data it is later evaluated on. Every call is a real call through gateway_app.call_model
(fallback disabled, so a failure shows up as a failure instead of another model's answer).

Usage:  python select_small_model.py [model ...]
        (default models: ollama/llama3.2:1b ollama/llama3.2:3b ollama/llama3.1:8b)
Writes: results/sentiment_selection.json
"""
from __future__ import annotations

import json
import statistics
import sys
from datetime import datetime, timezone
from pathlib import Path

import benchmark as bm
import gateway_app as gw

# 24 sentences written for model selection only; none appear in the benchmark.
DEV_SET = [
    ("The headphones sound amazing and the noise cancelling is superb.", "positive"),
    ("Our waiter was attentive and the dessert was the best I've had.", "positive"),
    ("Setup took two minutes and everything just worked.", "positive"),
    ("I'm thrilled with how quickly the refund was processed.", "positive"),
    ("This course explained recursion better than any textbook I've read.", "positive"),
    ("Lovely little cafe, friendly staff, will definitely return.", "positive"),
    ("The new keyboard is a joy to type on.", "positive"),
    ("Delivery came a day early and the packaging was perfect.", "positive"),
    ("The app crashes every time I try to upload a photo.", "negative"),
    ("Cold food, long wait, and the bill was wrong.", "negative"),
    ("I regret buying this laptop; the fan is unbearably loud.", "negative"),
    ("The instructions were confusing and two screws were missing.", "negative"),
    ("Terrible connection, my calls drop every few minutes.", "negative"),
    ("The paint started peeling after one week.", "negative"),
    ("I waited an hour on hold and nobody helped me.", "negative"),
    ("The shoes look nice but hurt my feet so much I returned them.", "negative"),
    ("The store opens at 9 am and closes at 6 pm on weekdays.", "neutral"),
    ("The laptop has 16 GB of RAM and a 512 GB SSD.", "neutral"),
    ("Your order number is 48213 and it will ship from Berlin.", "neutral"),
    ("The train to Ankara departs from platform 4.", "neutral"),
    ("The jacket is available in black, navy and grey.", "neutral"),
    ("The conference is scheduled for the second week of March.", "neutral"),
    ("This model uses two AA batteries.", "neutral"),
    ("The report contains three chapters and an appendix.", "neutral"),
]

PROMPTS = {
    "v1_starter": gw.PROMPT_VARIANTS["v1_starter"],
    "v2_defined": gw.PROMPT_VARIANTS["v2_defined"],
}


def evaluate(model: str, prompt_name: str) -> dict:
    template = PROMPTS[prompt_name]
    rows, latencies = [], []
    for text, label in DEV_SET:
        try:
            res = gw.call_model(model, template.format(review=text), fallback_model=model)
            pred = bm.parse_sentiment(res.text)
            latencies.append(res.latency_s)
            rows.append({"text": text, "expected": label, "output": res.text,
                         "predicted": pred, "correct": pred == label,
                         "latency_s": round(res.latency_s, 4)})
        except gw.GatewayError as exc:
            rows.append({"text": text, "expected": label, "output": "", "predicted": None,
                         "correct": False, "error": str(exc)})
    per_class = {c: f"{sum(r['correct'] for r in rows if r['expected'] == c)}/"
                    f"{sum(1 for r in rows if r['expected'] == c)}" for c in bm.LABELS}
    correct = sum(r["correct"] for r in rows)
    summary = {"model": model, "prompt": prompt_name, "correct": correct, "total": len(rows),
               "accuracy": round(correct / len(rows), 4), "per_class": per_class,
               "off_format": sum(1 for r in rows if r["predicted"] is None),
               "avg_latency_s": round(statistics.mean(latencies), 3) if latencies else None,
               "median_latency_s": round(statistics.median(latencies), 3) if latencies else None}
    print(f"{model:<22} {prompt_name:<11} acc={correct}/{len(rows)} {per_class} "
          f"off_format={summary['off_format']} avg={summary['avg_latency_s']}s", flush=True)
    return {"summary": summary, "rows": rows}


def main(argv: list[str]) -> int:
    overlap = {t for t, _ in DEV_SET} & {s[1] for s in bm.SENTIMENT_INPUTS}
    assert not overlap, f"dev set overlaps benchmark: {overlap}"
    models = argv or ["ollama/llama3.2:1b", "ollama/llama3.2:3b", "ollama/llama3.1:8b"]
    results = []
    for model in models:
        gw.call_model(model, "Say OK.", fallback_model=model)  # warm-up, not scored
        for prompt_name in PROMPTS:
            results.append(evaluate(model, prompt_name))
    out = Path(__file__).resolve().parent / "results" / "sentiment_selection.json"
    out.write_text(json.dumps({
        "timestamp_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "note": "Held-out dev set (not the benchmark inputs); used only to choose prompt + model.",
        "prompts": PROMPTS, "dev_set_size": len(DEV_SET),
        "results": results}, indent=2) + "\n")
    print(json.dumps([r["summary"] for r in results], indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
