# Week 10 Submission: AI-Native Teams - Gateway, Routing & Cost

**Student:** Zuhal Çolak  
**GitHub Account:** [zuhalcolak](https://github.com/zuhalcolak)  
**Standalone Repository:** https://github.com/zuhalcolak/week10-llm-gateway  
**Writeup:** https://github.com/zuhalcolak/week10-llm-gateway/blob/main/writeup.md  

---

## Deliverables Summary

- **Task-Aware Gateway (`starter/gateway_app.py`):** Routes `easy` (sentiment classification) to `EASY_MODEL` (`ollama/qwen2.5:0.5b`) and `hard` (Python bug explanation) to `HARD_MODEL` (`ollama/qwen2.5:3b`) through a single LiteLLM choke point (`call_model_with_metadata` / `call_model`). All model IDs and optional API keys are read from environment variables (`.env.example`; zero secrets committed).
- **Loop-Guarded Fallback:** On primary provider error or timeout (`GATEWAY_TIMEOUT_SECONDS=60`), falls back once to `FALLBACK_MODEL` (`ollama/qwen2.5:1.5b`) using an `attempted` set loop guard. Verified by offline unit tests (`test_gateway.py`, 8/8 passed) and a live fallback probe (`FB01`: `ollama/nonexistent-primary-model` -> `ollama/qwen2.5:1.5b` in `0.222s`).
- **Real 20-Request Benchmark (`starter/measure.py` & `starter/results/`):**
  - **Easy routed (`ollama/qwen2.5:0.5b`, 10 runs):** `9/10` accuracy, `0.061s` avg latency (`0.225s` P95), `$0.000000` local (`$0.000011`/req hosted small-tier eq).
  - **Hard routed (`ollama/qwen2.5:3b`, 10 runs):** `10/10` quality, `5.141s` avg latency (`7.315s` P95), `$0.000000` local (`$0.001747`/req hosted strong-tier eq).
  - **Easy on Strong baseline (`ollama/qwen2.5:3b`, 10 runs):** `10/10` accuracy, `0.192s` avg latency (`0.397s` P95), `$0.000190`/req hosted strong-tier eq.
- **Routing Policy & Projected Savings:**
  - **68.2%** lower latency and **94.0%** hosted cost reduction (or **100%** local) on easy tasks.
  - **9.2%** hosted savings (**9.8%** hybrid) on a 50/50 split; **28.6%** hosted savings (**30.3%** hybrid, `$3.58` / `$3.49` vs `$5.01` per 10k requests) on an 80% easy / 20% hard production mix.
- **Verification:** `pytest -v` (**8/8 passed**), `black --check .`, and `ruff check .` all clean.
