| run | task | model | n | mean latency (s) | p50 (s) | max (s) | tokens in/out | local $/req | projected $/req (ref) | quality |
|---|---|---|---|---|---|---|---|---|---|---|
| routed | easy | `ollama/llama3.2:1b` | 10 | 0.42 | 0.44 | 0.47 | 49.3/2.1 | $0 | $0.000009 (gpt-4o-mini) | 0.7 |
| routed | hard | `ollama/llama3.1:8b` | 10 | 52.79 | 55.54 | 66.5 | 41.6/254.2 | $0 | $0.002646 (gpt-4o) | 0.9 |
| baseline | easy | `ollama/llama3.1:8b` | 10 | 1.43 | 1.21 | 3.28 | 34.3/2 | $0 | $0.000106 (gpt-4o) | 1.0 |
| cheap-on-hard | hard | `ollama/llama3.2:1b` | 10 | 14.43 | 14.97 | 18.98 | 56.6/238.6 | $0 | $0.000152 (gpt-4o-mini) | 0.65 |
