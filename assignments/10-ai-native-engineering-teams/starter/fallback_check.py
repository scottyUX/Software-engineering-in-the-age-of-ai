"""Live (unmocked) verification of the gateway's fallback behaviour against real Ollama models.

Scenarios:
  1. primary succeeds                  -> no fallback
  2. primary errors (model not found)  -> FALLBACK_MODEL answers
  3. primary times out (tiny timeout)  -> FALLBACK_MODEL answers
  4. primary == fallback and it fails  -> single attempt, GatewayError (no loop)
  5. primary and fallback both fail    -> two attempts, GatewayError
  6. unsupported task                  -> ValueError, no model call

Usage:  python fallback_check.py   (writes results/fallback_verification.json)
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import gateway_app as gw

PROMPT = gw.SENTIMENT_PROMPT.format(review="Great value for the price, I would buy it again.")
MISSING = "ollama/does-not-exist-week10:latest"
MISSING_2 = "ollama/also-missing-week10:latest"


def scenario(name, expectation, fn):
    entry = {"scenario": name, "expected": expectation}
    try:
        res = fn()
        entry.update({"outcome": "returned", "requested_model": res.requested_model,
                      "model_used": res.model_used, "fallback_used": res.fallback_used,
                      "latency_s": round(res.latency_s, 4), "attempts": res.attempts,
                      "output": res.text})
    except gw.GatewayError as exc:
        entry.update({"outcome": "GatewayError", "error": str(exc), "attempts": exc.attempts})
    except ValueError as exc:
        entry.update({"outcome": "ValueError", "error": str(exc), "attempts": []})
    print(f"- {name}: {entry['outcome']} "
          f"attempts={[(a['model'], a['ok'], a.get('error_type')) for a in entry['attempts']]}")
    return entry


def main() -> int:
    checks = [
        scenario("1 primary succeeds", "no fallback, 1 attempt",
                 lambda: gw.call_model(gw.EASY_MODEL, PROMPT)),
        scenario("2 primary error -> fallback", "fallback_used=True, model_used=FALLBACK_MODEL",
                 lambda: gw.call_model(MISSING, PROMPT)),
        scenario("3 primary timeout -> fallback", "attempt 1 error_type=timeout, fallback answers",
                 lambda: gw.call_model(gw.HARD_MODEL, PROMPT, timeout=0.05)),
        scenario("4 primary == fallback, failing", "GatewayError after exactly 1 attempt",
                 lambda: gw.call_model(MISSING, PROMPT, fallback_model=MISSING)),
        scenario("5 primary and fallback fail", "GatewayError after exactly 2 attempts",
                 lambda: gw.call_model(MISSING, PROMPT, fallback_model=MISSING_2)),
        scenario("6 unsupported task", "ValueError, no model call",
                 lambda: gw.route("translate", PROMPT)),
    ]
    passed = [
        checks[0]["outcome"] == "returned" and not checks[0]["fallback_used"] and len(checks[0]["attempts"]) == 1,
        checks[1]["outcome"] == "returned" and checks[1]["fallback_used"] and checks[1]["model_used"] == gw.FALLBACK_MODEL,
        checks[2]["outcome"] == "returned" and checks[2]["fallback_used"] and checks[2]["attempts"][0]["error_type"] == "timeout",
        checks[3]["outcome"] == "GatewayError" and len(checks[3]["attempts"]) == 1,
        checks[4]["outcome"] == "GatewayError" and len(checks[4]["attempts"]) == 2,
        checks[5]["outcome"] == "ValueError",
    ]
    for entry, ok in zip(checks, passed):
        entry["pass"] = ok
    out = Path(__file__).resolve().parent / "results" / "fallback_verification.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps({
        "timestamp_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "config": {"EASY_MODEL": gw.EASY_MODEL, "HARD_MODEL": gw.HARD_MODEL,
                   "FALLBACK_MODEL": gw.FALLBACK_MODEL},
        "passed": f"{sum(passed)}/{len(passed)}", "checks": checks}, indent=2) + "\n")
    print(f"{sum(passed)}/{len(passed)} live fallback checks passed -> {out.name}")
    return 0 if all(passed) else 1


if __name__ == "__main__":
    sys.exit(main())
