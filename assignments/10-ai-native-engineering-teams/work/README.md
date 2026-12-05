# Week 10: LLM Gateway, Routing & Cost (Parwana Babakarkhil)

Two LLM tasks (easy: sentiment, hard: bug explanation) go through one LiteLLM gateway
(`starter/gateway_app.py`) with task-aware routing, a loop-guarded fallback, and latency/cost
measurement. All models run locally on Ollama, so no API keys are needed.

**Results and recommended policy:** see [`writeup.md`](writeup.md).

## Run it

```bash
cd starter
pip install -r requirements.txt
ollama pull llama3.2:1b && ollama pull llama3.2:3b && ollama pull llama3.1:8b
python -m pytest -q        # 7 tests, no Ollama needed (LiteLLM is faked)
python gateway_app.py      # two demo calls
python measure.py          # 10 inputs per task + baselines + fallback demo -> ../results/
python easy_check.py       # sentiment on all three models -> ../results/easy-models.md
```

Override any model with an environment variable, e.g. `HARD_MODEL=gpt-4o-mini` (then set
`OPENAI_API_KEY` in your environment; keys are never committed).

| File | What it is |
|---|---|
| `starter/gateway_app.py` | gateway: `pick_model()`, `call_model()` with fallback, `route()` |
| `starter/measure.py` | measurement runs, projected hosted cost, fallback demo |
| `starter/easy_check.py` | compares models on the easy task |
| `starter/test_gateway.py` | unit tests |
| `results/` | raw CSV + summaries from my run (2026-12-06) |
