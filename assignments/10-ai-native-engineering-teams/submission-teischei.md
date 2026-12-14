# Week 10 Submission - Thalia Eischeid

Week 10 Repository: https://github.com/teischei/week10-llm-gateway

Writeup: https://github.com/teischei/week10-llm-gateway/blob/main/writeup.md

This repository contains my LLM gateway and routing submission.

- LiteLLM provides one gateway function for task-aware routing across local Ollama models.
- Sentiment tasks use a smaller model, while bug explanation tasks use a stronger model.
- A separate fallback model handles a primary error or timeout without retrying in a loop.
- The repository includes 20 saved measurements with 10 easy and 10 hard requests, latency data, and local model cost per request.
- The routing policy explains the zero-dollar local cost comparison and the latency tradeoff.
- The README, tests, fallback evidence, results files, and writeup are included. No API keys or environment files are committed.
