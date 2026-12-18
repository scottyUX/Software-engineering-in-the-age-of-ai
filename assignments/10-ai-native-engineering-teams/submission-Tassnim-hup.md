# Week 10 Submission — Tassnim-hup

**Name:** Tassnim ghellab
**ID:** 2309115423
**GitHub:** Tassnim-hup

**Project repository:** https://github.com/Tassnim-hup/ai-week10-ai-gateway

## Summary
- **Gateway:** routes easy tasks to ollama/llama3.2:3b (local) and hard tasks to openai/gpt-4o-mini, with one fallback on error or timeout.
- **Fallback test:** passed. Fallback is used once, and a same-model fallback is skipped.
- **Measurements:** 20 requests, all succeeded on the primary model. Hosted hard route median 5.6 s; local 8B hard route median 42 s.
- **Cost:** local requests cost $0. Hosted hard route about $0.00019 per request from LiteLLM's price table. Projected savings are estimates.
- **Writeup:** writeup.md in the project repo, with the measurement history kept in measurements/.

## Verification
- fallback_test.py: passed.
- measure.py: 20 rows in measurements/results.csv.
