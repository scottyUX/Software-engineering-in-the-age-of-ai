"""Reproducible Week 10 routing and baseline benchmark."""

import csv
import json
import time
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

import gateway_app as app


SENTIMENT = [
    ("S01", "The product exceeded all my expectations.", "positive"),
    ("S02", "It broke after only two days of use.", "negative"),
    ("S03", "The package contains three batteries.", "neutral"),
    ("S04", "Excellent service and very helpful staff.", "positive"),
    ("S05", "I regret wasting my money on this.", "negative"),
    ("S06", "The device is available in black and white.", "neutral"),
    ("S07", "Setup was effortless and everything works perfectly.", "positive"),
    ("S08", "The application constantly crashes and loses my work.", "negative"),
    ("S09", "The meeting starts at nine tomorrow.", "neutral"),
    ("S10", "I would happily recommend this to my friends.", "positive"),
]

BUGS = [
    (
        "B01",
        "def average(xs):\n    return sum(xs) / len(xs)",
        "Empty input causes division by zero; guard or handle it.",
    ),
    (
        "B02",
        "def add_item(item, items=[]):\n"
        "    items.append(item)\n    return items",
        "Mutable default persists across calls; use None and initialize.",
    ),
    (
        "B03",
        "def callbacks():\n"
        "    return [lambda: i for i in range(3)]",
        "Late binding captures final i; bind i at creation.",
    ),
    (
        "B04",
        "def remove_negatives(xs):\n"
        "    for x in xs:\n"
        "        if x < 0:\n"
        "            xs.remove(x)\n"
        "    return xs",
        "Mutating list during iteration skips elements; filter or copy.",
    ),
    (
        "B05",
        "def first_match(xs, target):\n"
        "    for i in range(len(xs) + 1):\n"
        "        if xs[i] == target:\n"
        "            return i\n"
        "    return -1",
        "Off-by-one causes IndexError; use enumerate or correct range.",
    ),
    (
        "B06",
        "import threading\n"
        "counter = 0\n"
        "def increment():\n"
        "    global counter\n"
        "    old = counter\n"
        "    counter = old + 1\n"
        "# Called concurrently by multiple threads",
        "Non-atomic read-modify-write can lose updates; use a shared lock.",
    ),
    (
        "B07",
        "def read_config(path):\n"
        "    try:\n"
        "        with open(path) as f:\n"
        "            return f.read()\n"
        "    except Exception:\n"
        "        return ''",
        "Broad exception handling hides unrelated failures; catch specific errors.",
    ),
    (
        "B08",
        "def sorted_scores(scores):\n"
        "    return scores.sort()",
        "list.sort mutates in place and returns None; use sorted.",
    ),
    (
        "B09",
        "def copy_matrix(matrix):\n"
        "    copied = matrix.copy()\n"
        "    copied[0][0] = 99\n"
        "    return copied",
        "Shallow copy shares nested lists; use row copies or deepcopy.",
    ),
    (
        "B10",
        "def contains_admin(username):\n"
        "    return username in 'admin'",
        "Substring membership is not exact identity; use equality.",
    ),
]

OUT = Path("evidence")
OUT.mkdir(exist_ok=True)

RESULTS = OUT / "benchmark_results.jsonl"

# Avoid silently replacing previous experimental evidence.
if RESULTS.exists():
    raise SystemExit(
        "Benchmark results already exist. "
        "Archive them before starting another experiment."
    )

fields = [
    "id", "group", "task", "status",
    "requested_model", "actual_model",
    "latency_seconds", "prompt_tokens",
    "completion_tokens", "total_tokens",
    "reasoning_tokens", "finish_reason",
    "fallback_used", "attempts", "primary_error",
    "expected", "content", "quality_pass",
    "error", "timestamp_utc",
]

rows = []


def run_case(case_id, group, task, text, expected):
    prompt = (
        app.sentiment_prompt(text)
        if task == "easy"
        else app.bug_prompt(text)
    )

    requested = (
        app.HARD_MODEL
        if group == "baseline" or task == "hard"
        else app.EASY_MODEL
    )

    row = {
        "id": case_id,
        "group": group,
        "task": task,
        "expected": expected,
        "requested_model": requested,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
    }

    start = time.perf_counter()

    try:
        if group == "baseline":
            result = app.call_model(
                app.HARD_MODEL,
                prompt,
                return_metrics=True,
                allow_fallback=False,
                task=task,
            )
        else:
            result = app.route(
                task, prompt, return_metrics=True
            )

        row.update(asdict(result))
        row["status"] = "success"

        if task == "easy":
            row["quality_pass"] = (
                result.content.strip().lower() == expected
            )
        else:
            row["quality_pass"] = None

    except app.GatewayError as exc:
        row["status"] = "failed"
        row["error"] = str(exc)
        row["latency_seconds"] = round(
            time.perf_counter() - start, 4
        )

    rows.append(row)

    with RESULTS.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")

    print(
        f"{group:10} {case_id} "
        f"{row['status']:8} "
        f"model={row.get('actual_model', 'NONE')} "
        f"latency={row['latency_seconds']:.3f}s "
        f"tokens={row.get('total_tokens')} "
        f"fallback={row.get('fallback_used')} "
        f"quality={row.get('quality_pass')}",
        flush=True,
    )


def main():
    print("===== BENCHMARK CONFIGURATION =====")
    print("Easy:", app.EASY_MODEL)
    print("Hard:", app.HARD_MODEL)
    print("Fallback:", app.FALLBACK_MODEL)
    print("Timeout:", app.TIMEOUT)

    print("\n===== 10 ROUTED SENTIMENT REQUESTS =====")
    for case in SENTIMENT:
        run_case(case[0], "routed", "easy", case[1], case[2])

    print("\n===== 10 ROUTED BUG REQUESTS =====")
    for case in BUGS:
        run_case(case[0], "routed", "hard", case[1], case[2])
        time.sleep(5)

    print("\n===== 10 ALWAYS-STRONG BASELINE REQUESTS =====")
    for case in SENTIMENT:
        run_case(case[0], "baseline", "easy", case[1], case[2])
        time.sleep(5)

    with (OUT / "benchmark_results.csv").open(
        "w", encoding="utf-8", newline=""
    ) as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    print("\n===== BENCHMARK COMPLETED =====")
    print("Total attempted:", len(rows))
    print("Successful:", sum(
        r["status"] == "success" for r in rows
    ))
    print("Fallbacks:", sum(
        bool(r.get("fallback_used")) for r in rows
    ))
    print("Evidence:", RESULTS)


if __name__ == "__main__":
    main()
