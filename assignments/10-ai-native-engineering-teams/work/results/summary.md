| Policy | Task | Model | Runs | Median latency (s) | p90 latency (s) | Cost / request ($) | Total cost ($) | Accuracy |
|---|---|---|---|---|---|---|---|---|
| routed | easy | `ollama/llama3.2:1b` | 10 | 0.07 | 21.67 | 0.000000 | 0.000000 | 7/10 |
| routed | hard | `ollama/llama3.1:8b` | 10 | 14.43 | 21.14 | 0.000000 | 0.000000 | manual |
| strong | easy | `ollama/llama3.1:8b` | 10 | 0.18 | 0.23 | 0.000000 | 0.000000 | 10/10 |
| strong | hard | `ollama/llama3.1:8b` | 10 | 13.28 | 20.64 | 0.000000 | 0.000000 | manual |

- **routed** total for 20 requests: $0.000000
- **strong** total for 20 requests: $0.000000

**Projected hosted cost** (measured tokens priced as `gpt-4o-mini` for the cheap model and `gpt-4o` for the strong model, LiteLLM price table):

| Policy | Easy requests priced as | Hard requests priced as | Total, 20 requests ($) | Per 1M requests ($) |
|---|---|---|---|---|
| routed | `gpt-4o-mini` | `gpt-4o` | 0.031779 | 1,589 |
| strong | `gpt-4o` | `gpt-4o` | 0.032740 | 1,637 |
