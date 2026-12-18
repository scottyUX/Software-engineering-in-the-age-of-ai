# Starter — LLM Gateway & Routing (completed)

Two LLM tasks (easy: sentiment, hard: bug explanation) go through one `call_model`
choke point via **LiteLLM**, with task-aware routing and a one-step fallback.

## Setup
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
brew install ollama && ollama serve &          # or the installer from ollama.com
ollama pull llama3.2:1b && ollama pull llama3.1:8b && ollama pull qwen2.5:1.5b
```

## Run
```bash
python gateway_app.py     # two demo calls
python measure.py         # 10 inputs per task, routed vs "always strong" -> results/
pytest -q                 # offline tests for routing + fallback (litellm mocked)
```

## Config (env vars, all optional)
| Var | Default | Role |
|---|---|---|
| `EASY_MODEL` | `ollama/llama3.2:1b` | cheap/fast model for the easy task |
| `HARD_MODEL` | `ollama/llama3.1:8b` | stronger model for the hard task (and unknown tasks) |
| `FALLBACK_MODEL` | `ollama/qwen2.5:1.5b` | used once if the primary errors or times out |
| `LLM_TIMEOUT_S` | `120` | per-call timeout (60 s was too short for the 8B model on an M2, see writeup) |

To use a hosted model, set e.g. `HARD_MODEL=gpt-4o-mini` and `OPENAI_API_KEY` in your
shell. Keys are read from the environment and are never committed.

## Files
- `gateway_app.py` — gateway, routing rules and fallback
- `measure.py` — measurement script (latency, tokens, actual and projected cost, quality)
- `test_gateway.py` — routing and fallback tests
- `results/` — raw measurements and summary table
- `writeup.md` — config, results, routing policy, reflection
