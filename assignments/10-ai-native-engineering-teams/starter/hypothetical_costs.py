"""HYPOTHETICAL cloud-cost projection. This is NOT a measurement.

The real benchmark ran on local Ollama models, so every real API cost is $0 and a
percentage saving is undefined. To show what routing would save on a paid provider, this
script re-prices the *measured* token counts from results/benchmark_runs.json with
published OpenAI list prices.

Caveats (also in writeup.md):
  * Token counts come from the Llama tokenizer; OpenAI tokenizers count differently.
  * A hosted model would write answers of a different length.
  * Prices: https://developers.openai.com/api/docs/pricing (redirect target of
    https://platform.openai.com/docs/pricing), standard tier, fetched 2026-12-13;
    identical to LiteLLM 1.113.4's bundled price map.

Usage:  python hypothetical_costs.py   (writes results/hypothetical_costs.json)
"""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PRICES_PER_MTOK = {  # USD per 1M tokens (input, output)
    "gpt-4o-mini": (0.15, 0.60),
    "gpt-4o": (2.50, 10.00),
}
PRICE_SOURCE = ("https://developers.openai.com/api/docs/pricing (standard tier), "
                "fetched 2026-12-13")
SCENARIOS = {
    # name: (model for easy task, model for hard task) under routing; baseline = hard model for both
    "A: easy=local EASY_MODEL ($0), hard=gpt-4o-mini; baseline=gpt-4o-mini for both":
        ("local", "gpt-4o-mini"),
    "B: easy=gpt-4o-mini, hard=gpt-4o; baseline=gpt-4o for both":
        ("gpt-4o-mini", "gpt-4o"),
}


def price(model: str, tin: int, tout: int) -> float:
    if model == "local":
        return 0.0
    pin, pout = PRICES_PER_MTOK[model]
    return (tin * pin + tout * pout) / 1_000_000


def main() -> None:
    records = json.loads((HERE / "results" / "benchmark_runs.json").read_text())["records"]
    ok = [r for r in records if r["success"]]
    routed_easy = [r for r in ok if r["phase"] == "routed" and r["task"] == "sentiment"]
    routed_hard = [r for r in ok if r["phase"] == "routed" and r["task"] == "bug-explanation"]
    base_easy = [r for r in ok if r["phase"] == "baseline" and r["task"] == "sentiment"]

    def tokens(rs):
        return sum(r["input_tokens"] for r in rs), sum(r["output_tokens"] for r in rs)

    out = {"label": "HYPOTHETICAL - not measured", "price_source": PRICE_SOURCE,
           "prices_usd_per_1m_tokens": PRICES_PER_MTOK,
           "token_basis": {"routed_easy": tokens(routed_easy), "routed_hard": tokens(routed_hard),
                           "baseline_easy_on_strong": tokens(base_easy)},
           "scenarios": {}}
    for name, (easy_model, hard_model) in SCENARIOS.items():
        hard_cost = price(hard_model, *tokens(routed_hard))
        routing = price(easy_model, *tokens(routed_easy)) + hard_cost
        # Baseline: sentiment answered by the strong model, so use the tokens the strong
        # (8B) model actually produced for those prompts in the baseline phase.
        baseline = price(hard_model, *tokens(base_easy)) + hard_cost
        saved = baseline - routing
        out["scenarios"][name] = {
            "routing_cost_usd_20_requests": round(routing, 6),
            "always_strong_cost_usd_20_requests": round(baseline, 6),
            "absolute_savings_usd": round(saved, 6),
            "savings_percent": round(saved / baseline * 100, 2) if baseline else None,
            "sentiment_only_savings_percent": round(
                (price(hard_model, *tokens(base_easy)) - price(easy_model, *tokens(routed_easy)))
                / price(hard_model, *tokens(base_easy)) * 100, 2),
        }
        # Projection per 1,000 requests for other easy/hard traffic mixes, using the
        # measured average tokens per request of each route.
        per_req = {
            "easy_routed": price(easy_model, *tokens(routed_easy)) / len(routed_easy),
            "easy_strong": price(hard_model, *tokens(base_easy)) / len(base_easy),
            "hard": hard_cost / len(routed_hard),
        }
        mixes = {}
        for easy_share in (0.5, 0.8, 0.95):
            r = 1000 * (easy_share * per_req["easy_routed"] + (1 - easy_share) * per_req["hard"])
            b = 1000 * (easy_share * per_req["easy_strong"] + (1 - easy_share) * per_req["hard"])
            mixes[f"{int(easy_share * 100)}% easy / {int(round((1 - easy_share) * 100))}% hard"] = {
                "routing_usd_per_1000": round(r, 5), "always_strong_usd_per_1000": round(b, 5),
                "savings_percent": round((b - r) / b * 100, 2)}
        out["scenarios"][name]["traffic_mix_projection_per_1000_requests"] = mixes
    (HERE / "results" / "hypothetical_costs.json").write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
