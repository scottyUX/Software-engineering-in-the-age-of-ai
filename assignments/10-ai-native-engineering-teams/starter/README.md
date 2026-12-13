# Week 10 - LLM Gateway, Task-Aware Routing & Cost

A task-aware LLM gateway built on **LiteLLM** that routes easy and hard tasks to different models through a single choke point (`call_model_with_metadata` / `call_model`), automatically falls back once on error or timeout with an explicit loop guard, and tracks real latency, token usage, and cost.

## Routing & Fallback Architecture

All model identifiers and optional cloud credentials are configured via environment variables (never committed; see [`.env.example`](.env.example)):

| Env Variable | Default | Role |
|---|---|---|
| `EASY_MODEL` | `ollama/qwen2.5:0.5b` | Fast, low-cost model for `easy` tasks (sentiment classification) |
| `HARD_MODEL` | `ollama/qwen2.5:3b` | Stronger reasoning model for `hard` tasks (Python bug explanation & fix) |
| `FALLBACK_MODEL` | `ollama/qwen2.5:1.5b` | Distinct mid-tier fallback triggered once on primary error or timeout |
| `OLLAMA_API_BASE` | `http://localhost:11434` | Local Ollama endpoint for `ollama/*` models |
| `GATEWAY_TIMEOUT_SECONDS` | `60` | Per-call timeout before falling back |

## Prerequisites

- **Python 3.11+**
- **Ollama** (if running local `$0` models): install via `brew install ollama` (macOS) or https://ollama.com

## Setup & Local Run

1. Create a virtual environment and install dependencies:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

2. Pull the three local models and start Ollama (or export hosted provider keys like `OPENAI_API_KEY` and override `EASY_MODEL`/`HARD_MODEL`/`FALLBACK_MODEL`):
   ```bash
   ollama serve &
   ollama pull qwen2.5:0.5b
   ollama pull qwen2.5:1.5b
   ollama pull qwen2.5:3b
   ```

3. Run the gateway demo:
   ```bash
   python gateway_app.py
   ```

4. Run the 20-request benchmark (10 easy + 10 hard + always-strong baseline + live fallback probe):
   ```bash
   python measure.py
   ```

5. Run offline unit tests (all LiteLLM calls mocked):
   ```bash
   pytest -v
   ```

## Files

- `gateway_app.py` - LiteLLM gateway choke point, task router, loop-guarded fallback, and cost telemetry
- `measure.py` - Benchmark runner producing `results/runs.json`, `results/runs.csv`, and `results/summary.md`
- `test_gateway.py` - 8 unit tests covering routing, error/timeout fallback, loop guard, and cost calculations
- `.env.example` - Configuration template (no real secrets)
- `results/` - Raw benchmark outputs and summary table
- `writeup.md` - Complete Week 10 report, 20-run measurements, routing policy, and reflection
