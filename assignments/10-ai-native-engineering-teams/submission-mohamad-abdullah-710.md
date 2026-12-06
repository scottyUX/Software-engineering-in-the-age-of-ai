# Week 10 Submission: Mohamad Abdullah Abd

**Project repository:** https://github.com/mohamad-abdullah-710/week10-ai-gateway

This public repository contains a LiteLLM gateway that routes the easy sentiment task to a local Ollama model and the hard bug-explanation task to Gemini 3 Flash, with a one-shot, loop-proof fallback to Gemini 3.5 Flash-Lite that I tested with forced errors and timeouts and that also handled real free-tier rate limits. I measured 10 inputs per task plus a strong-model baseline (latency, list-price cost and a quality check) and recommend routing easy tasks to the cheap model, which saves about 17% at a 50/50 traffic mix and about 65% when most traffic is easy. `writeup.md` and `results/` hold the config, all measurements, the policy and what I learned; the API key is read from an environment variable and is not committed.
