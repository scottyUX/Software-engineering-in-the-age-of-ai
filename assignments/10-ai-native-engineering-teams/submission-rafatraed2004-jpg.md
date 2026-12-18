# Week 10 — Model routing and cost

The gateway uses a small model for sentiment and a larger one for Python bug explanations. If a call fails, it tries one fallback. All four routing and fallback tests passed.

The benchmark covers 20 routed requests and 10 baseline requests. Average latency dropped from 11.936 to 10.929 seconds for the same mix of tasks. The models ran locally, so both routes had zero provider fees.

[Project](https://github.com/rafatraed2004-jpg/ai-engineering-assignments/tree/ccfcd9b1ce27151abf68fbd543fde028e9be6694/week10-gateway) · [Writeup](https://github.com/rafatraed2004-jpg/ai-engineering-assignments/blob/ccfcd9b1ce27151abf68fbd543fde028e9be6694/week10-gateway/writeup.md) · [Benchmark CSV](https://github.com/rafatraed2004-jpg/ai-engineering-assignments/blob/ccfcd9b1ce27151abf68fbd543fde028e9be6694/week10-gateway/benchmark-results.csv)

Prepared with Codex assistance.
