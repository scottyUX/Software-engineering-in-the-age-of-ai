# Week 10 — AI-Native Teams: Dilara Gültekin

- **Repository:** https://github.com/dilaragultekin/week10-llm-gateway
- **Write-up:** https://github.com/dilaragultekin/week10-llm-gateway/blob/main/writeup.md
- **Results:** https://github.com/dilaragultekin/week10-llm-gateway/blob/main/results/summary.md

## Routing + fallback (LiteLLM gateway, free local Ollama models, no keys)
| Task | Primary | Fallback (one attempt) |
|---|---|---|
| Sentiment (easy) | `ollama/llama3.2:3b` | `ollama/llama3.1:8b` (falls back up) |
| Bug explanation (hard) | `ollama/llama3.1:8b` | `ollama/llama3.2:3b` (falls back down) |

Any error or timeout falls back once; never to the same model; if both fail, `GatewayError` (no loop).
Shown with real calls (missing model, 0.05 s timeout, loop guard, both fail) and 18 unit tests.

## Results (10 inputs per task, final run)
| Route | Latency mean | Ref. cost / request* | Correct |
|---|---|---|---|
| easy → 3B | 0.07 s | $0.000009 | 90% |
| hard → 8B | 15.13 s | $0.003652 | 90% |
| baseline: easy → 8B | 0.27 s | $0.000114 | 90% |

*Local cost is $0; projected with the same tokens at gpt-4o-mini / gpt-4o prices (LiteLLM price table).
`llama3.2:1b` was tried first for the easy route and rejected (6/10); `llama3.2:3b` scored 19/20 over two runs vs 17/20 for the strong model.

## Policy and savings
Small model for short classification, strong model for generation; each model must pass its route's eval set.
Easy requests: −92% cost, 3.9× faster. Total vs always-strong: **2.8%** at 50% easy traffic, **10.2%** at 80%, **20.2%** at 90%.
The strong route's long answers are ~99.8% of the cost at a 50% easy mix (97.8% at 90% easy, 80.4% at 99% easy), so output length is the next lever.
