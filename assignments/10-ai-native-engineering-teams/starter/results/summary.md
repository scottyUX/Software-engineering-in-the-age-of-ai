# Benchmark Summary (20 Routed Runs + Baseline + Fallback Probe)

- **EASY_MODEL:** `ollama/qwen2.5:0.5b` (local = `$0.00`; hosted small-tier eq: `gpt-4o-mini` at `$0.15/$0.60` per 1M)
- **HARD_MODEL:** `ollama/qwen2.5:3b` (local = `$0.00`; hosted strong-tier eq: `gpt-4o` at `$2.50/$10.00` per 1M)
- **FALLBACK_MODEL:** `ollama/qwen2.5:1.5b`

## Route Comparison

| Route | Runs | Quality | Avg Latency (s) | P95 Latency (s) | Avg Tokens (in+out) | Actual Cost / Req (Local) | Hosted Eq. Cost / Req |
|---|---:|---:|---:|---:|---:|---:|---:|
| Easy routed (`ollama/qwen2.5:0.5b`) | 10 | 9/10 | 0.061 | 0.225 | 67.9 + 2 | $0.000000 | $0.000011 |
| Hard routed (`ollama/qwen2.5:3b`) | 10 | 10/10 | 5.141 | 7.315 | 85.2 + 153.4 | $0.000000 | $0.001747 |
| Easy on Strong baseline (`ollama/qwen2.5:3b`) | 10 | 10/10 | 0.192 | 0.397 | 67.9 + 2 | $0.000000 | $0.000190 |

## Live Fallback Probe
- Requested: `ollama/nonexistent-primary-model` -> Fell back to: `ollama/qwen2.5:1.5b`
- `used_fallback`: `True` | Latency: `0.222s` | Quality OK: `True`

## Projected Savings
- **Easy-task latency reduction:** **68.2%** faster vs. always using `HARD_MODEL`.
- **50/50 split (20 runs, hosted-tier pricing):** `$0.017584` vs. `$0.019368` (**9.2% savings**; **9.8%** with local easy model).
- **80/20 production traffic split (10,000 requests, hosted-tier pricing):** `$3.58` vs. `$5.01` (**28.6% savings**).
