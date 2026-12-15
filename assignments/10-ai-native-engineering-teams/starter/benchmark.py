"""Benchmark 10 easy (sentiment) + 10 hard (bug-explanation) inputs through gateway_app."""

import json
import statistics
import time

import gateway_app

EASY_INPUTS = [
    "This product totally changed my morning routine!",
    "Arrived late and the packaging was torn.",
    "It works as described, nothing special.",
    "Best purchase I have made all year!",
    "Stopped working after two days. Very disappointed.",
    "Delivery was on time and the color matches the photos.",
    "Terrible customer support, waited an hour with no reply.",
    "Super intuitive setup and great battery life.",
    "The material feels a bit cheap for the price.",
    "Does the job for basic everyday use.",
]

HARD_INPUTS = [
    "def avg(xs): return sum(xs) / len(xs)",
    "def append_item(x, items=[]): items.append(x); return items",
    "def is_even(n): return n % 2 == 1",
    "for i in range(len(arr)): arr.pop(i)",
    "if user.name == None or '': return 'anon'",
    "def read_first(path): f = open(path); return f.readline()",
    "def find_max(nums): m = 0\nfor n in nums:\n  if n > m: m = n\nreturn m",
    "def merge(a, b): return a.update(b)",
    "def retry(fn):\n  try: return fn()\n  except: pass",
    "async def fetch_all(urls): return [requests.get(u) for u in urls]",
]


def run_benchmark() -> None:
    results = []

    for idx, text in enumerate(EASY_INPUTS, start=1):
        t0 = time.perf_counter()
        out = gateway_app.classify_sentiment(text)
        dt = time.perf_counter() - t0
        results.append(
            {
                "run": idx,
                "task": "easy",
                "model": gateway_app.EASY_MODEL,
                "latency_s": round(dt, 2),
                "cost_usd": 0.0,
                "output_preview": out.splitlines()[0][:60],
            }
        )

    for idx, code in enumerate(HARD_INPUTS, start=1):
        t0 = time.perf_counter()
        out = gateway_app.explain_bug(code)
        dt = time.perf_counter() - t0
        results.append(
            {
                "run": idx,
                "task": "hard",
                "model": gateway_app.HARD_MODEL,
                "latency_s": round(dt, 2),
                "cost_usd": 0.0,
                "output_preview": out.splitlines()[0][:60],
            }
        )

    easy_lat = [r["latency_s"] for r in results if r["task"] == "easy"]
    hard_lat = [r["latency_s"] for r in results if r["task"] == "hard"]

    summary = {
        "easy_avg_s": round(statistics.mean(easy_lat), 2),
        "easy_min_s": min(easy_lat),
        "easy_max_s": max(easy_lat),
        "hard_avg_s": round(statistics.mean(hard_lat), 2),
        "hard_min_s": min(hard_lat),
        "hard_max_s": max(hard_lat),
        "total_cost_usd": 0.0,
    }
    print("=== BENCHMARK_JSON ===")
    print(json.dumps({"results": results, "summary": summary}, indent=2))


if __name__ == "__main__":
    run_benchmark()
