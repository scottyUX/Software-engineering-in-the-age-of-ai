| Pass | Task | Model | Runs | Median latency (s) | p90 latency (s) | Avg tokens in/out | Actual $/req | Projected hosted $/req | Quality |
|---|---|---|---|---|---|---|---|---|---|
| routed | easy | ollama/llama3.2:1b | 10 | 0.05 | 0.06 | 49 / 2 | 0.000000 | 0.000009 | 7/10 |
| routed | hard | ollama/llama3.1:8b, ollama/qwen2.5:1.5b | 10 | 63.62 | 70.06 | 52 / 225 | 0.000000 | 0.001359 | 7/10 |
| baseline | easy | ollama/llama3.1:8b | 10 | 0.55 | 0.60 | 34 / 2 | 0.000000 | 0.000105 | 10/10 |
| baseline | hard | ollama/llama3.1:8b, ollama/qwen2.5:1.5b | 10 | 56.48 | 69.35 | 50 / 228 | 0.000000 | 0.001623 | 8/10 |

Projected hosted cost for the 20 requests: routed $0.013674 vs baseline $0.017278 (saving 20.9%).
Total wall time: routed 596.9s vs baseline 581.9s.
