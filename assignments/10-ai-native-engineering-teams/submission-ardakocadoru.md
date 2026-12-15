# Week 10 Submission: Arda Kocadoru

**Repository:** https://github.com/ardakocadoru/week10-llm-gateway
**Write-up:** https://github.com/ardakocadoru/week10-llm-gateway/blob/main/writeup.md

- **Routing:** every call goes through one LiteLLM gateway. Easy tasks (sentiment) go to a local
  `llama3.1:8b`, hard tasks (bug fixing) to `gemini-3.6-flash`.
- **Fallback:** on an error, a timeout or an empty answer the request goes once to the other
  provider, so there are no loops. Tested with four forced failures. It also held in a real outage:
  `gemini-3.8-flash` failed 73 of 81 requests and the local model answered all 73.
- **Measurement:** 20 routed runs, plus the same inputs on other models for comparison. Every answer
  is graded: labels must match and fixed code must pass tests.

| Route | Model | Median latency | Cost per request | Correct |
|---|---|---|---|---|
| Easy | `llama3.1:8b` (local) | 0.43 s | $0 | 9/10 |
| Hard | `gemini-3.6-flash` | 20.74 s | $0.003298 | 10/10 |

- **Recommended policy:** easy tasks local, hard tasks on the cheaper `gemini-3.5-flash-lite`, which
  also fixed 10/10 bugs. Projected saving against "always strong": 89% at 50% easy traffic, 97% at
  95%. The write-up lists what these small samples cannot show.
- **Keys** come only from the environment and were never committed.
