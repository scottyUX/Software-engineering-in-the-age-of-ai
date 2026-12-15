# Week 10 Submission: Efeblk

- **Repository:** https://github.com/Efeblk/week10-llm-gateway
- **Gateway Implementation:** https://github.com/Efeblk/week10-llm-gateway/blob/main/starter/gateway_app.py
- **Writeup:** https://github.com/Efeblk/week10-llm-gateway/blob/main/writeup.md
- **Raw Benchmark Logs:** https://github.com/Efeblk/week10-llm-gateway/tree/main/results

## Summary
- **Gateway & Routing (`starter/gateway_app.py`):** Single LiteLLM choke point (`call_model_with_meta` / `call_model`) with env-driven configuration (zero committed secrets):
  - `EASY_MODEL`: `ollama_chat/qwen3:1.7b` (local, `$0`, `think=False`)
  - `HARD_MODEL`: `ollama_chat/llama3.1:8b` (local, `$0`)
  - `FALLBACK_MODEL`: `ollama_chat/qwen3:1.7b` with `_tried` set loop guard (at most one fallback retry; never loops on self-fallback or double failure).
- **Benchmark Results (20 routed runs + 10 strong-model baseline runs on RTX 4070 SUPER):**
  - **Easy (10 sentiment runs on `qwen3:1.7b`):** `10/10` accuracy (incl. `3/3` neutral), `0.292 s` mean / `0.050 s` warm latency, `$0` actual local cost (`$0.0000094` hosted `gpt-4o-mini` equiv. vs `$0.0001403` `gpt-4o` baseline).
  - **Hard (10 Python bug runs on `llama3.1:8b`):** `9/10` diagnosis / `10/10` working fixes (manual audit caught a backwards explanation on `closed_file_read`), `1.415 s` mean latency, `$0` actual local cost (`$0.0013358` hosted `gpt-4o` equiv.).
  - **Projected savings vs. always-strong (`gpt-4o`):** **9.5%** (50/50 mix), **29.6%** (80/20 mix), **66.6%** (95/5 mix) with hybrid local easy + hosted hard (**8.9% / 27.6% / 62.2%** all-hosted tiered).
- **Verification:** `pytest -v` (**8 passed, 0 failed**), live forced-error (`NotFoundError`) and forced-timeout (`0.001 s`) fallback proofs saved in `results/fallback_demo.json`.
