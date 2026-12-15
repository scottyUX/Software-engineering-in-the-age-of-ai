# Week 10 — AI-Native Teams: Gateway, Routing & Cost

**Student:** Hacer Dilara Kivrak

I have completed the Week 10 assignment.

## Repository

- [Project Repository](https://github.com/hacerdilarakivrak/week10-ai-gateway)
- [Starter Folder](https://github.com/hacerdilarakivrak/week10-ai-gateway/tree/main/starter)
- [Full Writeup](https://github.com/hacerdilarakivrak/week10-ai-gateway/blob/main/starter/writeup.md)
- [Benchmark Results](https://github.com/hacerdilarakivrak/week10-ai-gateway/blob/main/starter/results.csv)

## Implementation

- Implemented task-aware routing through LiteLLM.
- Used Ollama Llama 3.1 8B for easy sentiment classification tasks.
- Used Gemini 3.6 Flash for hard bug-explanation tasks.
- Implemented cloud and local fallback mechanisms for errors and timeouts.
- Prevented infinite fallback loops and duplicate model attempts.
- Configured API credentials through environment variables.

## Benchmark Results

| Route | Requests | Average Latency | Average Estimated Cost | Quality |
|---|---:|---:|---:|---:|
| Easy | 10 | 2.5981 s | $0.00000000 | 90% |
| Hard | 10 | 16.9727 s | $0.00393833 | 100% |

- Successful requests: 20/20
- Overall evaluated quality: 95%
- Total estimated API cost: $0.03938325
- Successful fallback requests: 1
- Automated fallback tests: 5/5 passed

Hard-task quality was evaluated through manual review.

## Routing Policy

I recommend using the local model for simple tasks and the stronger cloud model for complex tasks, with bounded fallback attempts to improve reliability and control API costs.

The strong-model baseline was limited by the provider's rate limit. Therefore, projected savings are estimates rather than fully measured savings. Detailed calculations, pricing assumptions, limitations, and learning outcomes are included in the full writeup.