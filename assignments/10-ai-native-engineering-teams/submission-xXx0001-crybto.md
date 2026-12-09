# Week 10 Submission (AI-Native Teams): Riza Arslan

**Repository:** https://github.com/xXx0001-crybto/week10-llm-gateway

LiteLLM gateway with task-aware routing and a loop-guarded fallback, measured on local Ollama models.

| Deliverable | Link |
|---|---|
| Writeup (config, results table, policy, what I learned) | [`writeup.md`](https://github.com/xXx0001-crybto/week10-llm-gateway/blob/main/writeup.md) |
| Gateway code (routing and fallback) | [`gateway_app.py`](https://github.com/xXx0001-crybto/week10-llm-gateway/blob/main/gateway_app.py) |
| Benchmark results | [`results/`](https://github.com/xXx0001-crybto/week10-llm-gateway/tree/main/results) |

- **Routing:** easy task to `llama3.2:3b`, hard task to `llama3.1:8b`; fallback to the small model once on error or timeout (no loops). Keys and models come from environment variables; nothing secret is committed.
- **Measured (10 inputs per task + baseline):** easy 0.05 s median, hard 5.6 s median; quality 8/10 on easy for both models, 10/10 on hard.
- **Policy:** small model for easy tasks, strong model for hard ones. Projected saving is **3%** on this 50/50 mix (92% per easy request), rising to about 22% when 90% of traffic is easy.
