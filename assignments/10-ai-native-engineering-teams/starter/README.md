# Week 10 — LLM Gateway, Task-Aware Routing & Fallback (Gizem Sel)

Two LLM tasks (easy: sentiment, hard: bug-explanation) go through **one** choke point,
`call_model()` in `gateway_app.py`, which calls every model via **LiteLLM**. `route()`
picks the model per task, `call_model()` falls back once on error/timeout, and every
call reports the model actually used, latency, tokens and API cost.

Results, methodology and the routing policy are in [`writeup.md`](writeup.md).

## Files
| File | Purpose |
| --- | --- |
| `gateway_app.py` | Gateway: config, `route()`, `call_model()` with fallback, cost/latency metrics, the two tasks |
| `test_gateway.py` | 25 pytest regression tests (LiteLLM mocked: routing, fallback, timeout, loops, secrets, cost maths) |
| `fallback_check.py` | Live (unmocked) fallback verification against real Ollama models |
| `benchmark.py` | Reproducible real benchmark: 20 routed runs + always-strong baseline + quality probe |
| `select_small_model.py` | Chooses the small model + sentiment prompt on a held-out 24-sentence dev set (not the benchmark inputs) |
| `hypothetical_costs.py` | Clearly-labelled **hypothetical** cloud re-pricing of the measured token counts |
| `results/` | Final (v2) raw runs (JSON + CSV), `summary.json`, `quality_review.md`, model-selection results, live fallback evidence, test output |
| `results/v1_llama3.2-1b/` | Archived first run with `llama3.2:1b` as `EASY_MODEL` (kept for the before/after comparison) |
| `.env.example` | Placeholder configuration (no real keys) |

## Installation
Requirements: Python 3.10–3.12 (tested with 3.12.15; LiteLLM wheels for very new Pythons
may lag), [Ollama](https://ollama.com) running locally.

```bash
cd assignments/10-ai-native-engineering-teams/starter
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt pytest
```

Pull the three local models (all free; ~11.3 GB total disk):
```bash
ollama pull llama3.2:3b      # EASY_MODEL     (~2.0 GB)
ollama pull llama3.1:8b      # HARD_MODEL     (~4.9 GB)
ollama pull mistral          # FALLBACK_MODEL (~4.4 GB)
ollama list
```

## Environment setup
No API key is needed for the default (all-local) configuration. Configuration is read
from environment variables; `.env.example` lists them with placeholder values. The app
does not auto-load `.env`, so export the values you need:

```bash
cp .env.example .env          # .env is git-ignored; edit locally
set -a; source .env; set +a   # export into the current shell
```

## Model configuration
| Variable | Default | Role |
| --- | --- | --- |
| `EASY_MODEL` | `ollama/llama3.2:3b` | small/cheap model for the easy task |
| `HARD_MODEL` | `ollama/llama3.1:8b` | stronger model for the hard task |
| `FALLBACK_MODEL` | `ollama/mistral:latest` | used once if the primary errors or times out |
| `GATEWAY_TIMEOUT_S` | `180` | per-attempt timeout of the primary call |
| `GATEWAY_FALLBACK_TIMEOUT_S` | `180` | timeout of the fallback call |
| `GATEWAY_TEMPERATURE` | `0` | sampling temperature (0 = more reproducible) |
| `SENTIMENT_PROMPT_VERSION` | `v1_starter` | sentiment prompt (`v1_starter` = starter prompt, `v2_defined` = tested and rejected) |

Routing rules (`TASK_TIERS` in `gateway_app.py`): `easy`/`sentiment` → `EASY_MODEL`,
`hard`/`bug-explanation` → `HARD_MODEL`; any other task raises `ValueError` before a
model is called. Policy `always_strong` sends every task to `HARD_MODEL` (baseline).

To use a hosted model, set e.g. `HARD_MODEL=gpt-4o-mini` and export `OPENAI_API_KEY`
in your shell; LiteLLM reads the key from the environment and it never appears in code.

## How to run
```bash
python gateway_app.py
```
Prints one gateway log line per call to stderr (`model`, `requested`, `fallback`,
`latency`, `tokens`, `cost`) and the two answers to stdout.

## How to run tests
```bash
python -m pytest -v test_gateway.py     # offline, ~2 s, LiteLLM is mocked (25 tests)
python fallback_check.py                # live: needs Ollama + the three models
```

## How to reproduce the benchmark
```bash
python benchmark.py                     # ~5-15 min on an M2 / 16 GB (memory pressure dominates)
python hypothetical_costs.py            # optional, re-prices measured tokens (hypothetical)
python select_small_model.py            # optional, ~1 min: dev-set prompt/model selection
                                        # needs: ollama pull llama3.2:1b
python benchmark.py --summarize-only results/benchmark_runs.json --out /tmp/recheck
```
Writes `results/benchmark_runs.json` (full records incl. outputs and attempts),
`results/benchmark_runs.csv` and `results/summary.json`. `--skip-baseline` and
`--skip-probe` shorten the run. Latency depends heavily on hardware and memory pressure,
so absolute numbers will differ between machines.

## Expected behavior
- Sentiment requests are answered by `EASY_MODEL`, bug explanations by `HARD_MODEL`.
- If the primary fails (e.g. model missing, Ollama error) or exceeds its timeout, the
  gateway makes exactly one call to `FALLBACK_MODEL`; the result has
  `fallback_used=True` and `model_used=FALLBACK_MODEL`.
- If primary and fallback are the same model, only one attempt is made.
- If both fail, `GatewayError` is raised with the (redacted) error of each attempt.
- Local Ollama calls report an API cost of `$0` (hardware and electricity not included).

## Known limitations
- All measured costs are $0 because every model is local; the dollar comparison with a
  paid provider in `writeup.md` is explicitly hypothetical.
- The small model reaches 9/10 (90%) sentiment accuracy on the benchmark and misses one
  neutral input; 90% is our own quality target, measured on only 10 inputs.
- Latency was measured on one laptop with other apps running; single run per input.
- Bug-explanation quality is judged with a keyword heuristic plus a manual review, not
  a validated benchmark.
- No streaming, caching, rate limiting, or budget enforcement in the gateway.
