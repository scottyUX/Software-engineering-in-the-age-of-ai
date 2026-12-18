| Pass | Task | Model | Runs | Median latency (s) | p90 latency (s) | Avg tokens in/out | Actual $/req | Projected hosted $/req | Quality |
|---|---|---|---|---|---|---|---|---|---|
| routed | easy | ollama/llama3.2:1b | 10 | 0.06 | 0.07 | 49 / 2 | 0.000000 | 0.000009 | 7/10 |
| routed | hard | ollama/llama3.1:8b | 10 | 51.30 | 76.36 | 42 / 311 | 0.000000 | 0.003215 | 10/10 |
| baseline | easy | ollama/llama3.1:8b | 10 | 0.57 | 0.59 | 34 / 2 | 0.000000 | 0.000105 | 10/10 |
| baseline | hard | ollama/llama3.1:8b | 10 | 50.94 | 75.04 | 42 / 311 | 0.000000 | 0.003215 | 10/10 |

Projected hosted cost for the 20 requests: routed $0.032236 vs baseline $0.033198 (saving 2.9%).
Total wall time: routed 553.9s vs baseline 553.5s.
